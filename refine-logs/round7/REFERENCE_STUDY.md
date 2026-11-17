# Round 7 reference study (2026-11-17)

Read-only study of analog-canvas (AGPL-3.0, HEAD ab2b0ea; ideas only) and virtuoso-bridge-lite (MIT, HEAD c07f3e4), plus a map of our round-2 repo. Six readers and one critic; paths refer to the clones at those commits.

---

# Completeness critique: analog-canvas (AC), virtuoso-bridge-lite (VB), and our repo

The paths below are relative to these roots:
- AC = `/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/ext/analog-canvas` (HEAD ab2b0ea, AGPL-3.0-only)
- VB = `/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/ext/virtuoso-bridge-lite` (MIT)
- OURS = `/home/user/Netlist2Schematic`, read only through `git show`.

I ran nothing from either clone. The one exception is a read of a vendored archive with `tar -tzf` / `tar -xzOf`, to see its LICENSE and package.json.

## (a) Claims

### Spot-checks (6)

**1. AC compactness self-check, and the claim that no code computes it: CONFIRMED.**
- The text is at `AC/docs/agent/circuit-style-knowledge.md:73-77`:
  - U ≥ 0.36, target about 0.45, below 0.40 "reads loose";
  - nearest neighbour ≤ 55;
  - strip ≤ 3.5;
  - U = n·3600 / ((Δx+80)(Δy+80)), and "Cells count separately".
- The pitch table is at `:40-51`.
- I searched `apps/ packages/ scripts/ worker/ eda/` for `utiliz|utilis|nearestNeighbo|nearest-neighbo|nearest neighbo`. No source file matches; the only hits are copies of the doc in `apps/mcp-server/src/resources.generated.ts`.
- **Caveat the readers missed.** The repo has no data or code showing how these numbers were derived from "human-drawn Gallery circuits". The whole public Gallery wall was **119 entries (~5 MB)** in the 2026-08-31 snapshot (`AC/fixtures/gallery-redline/README.md:14,18`). So the targets rest on at most about 119 community drawings, by unknown authors, and cannot be reproduced.
- We should recalibrate them on our own official dev drawings. AC's numbers can be cited only as practitioner guidance.

**2. `layout-check.ts` thresholds and the WL twin test: CONFIRMED, with two important caveats.**
- Constants (`AC/apps/editor/src/layout-check.ts:43-55`): `JOG=20`, `MISS={1,15}`, `CLOSE_DOTS=10`, `TWIN_ROWS=40`.
- Near-column: dy∈[40,160], dx≤40. Near-row: dx∈[40,200], dy≤40. Both apply only to the same family **and** the same rotation (`:336-362`).
- Mirrored twin: same rotation, exactly one flipped horizontally (`:410-438`).
- `structuralTwins` (`AC/apps/editor/src/netlist-match.ts:314-367`): 6 rounds, colour classes of exactly 2, pairs on identical nets excluded.
- **Caveat (i):** twins come from the drawing's own wiring (`resolveDocumentLogicalNets`, `layout-check.ts:366-399`), not from the netlist. Supplies are coloured from the `ground`, `named-ground` and `vdd-port` symbols.
- **Caveat (ii):** MOS roles are only `g`/`ds`, the body gets none (`:80-88`), and the refinement is exact. As a result, **a single-ended 5T OTA yields no twins**:
  - After round 1, net x = {M1.ds, M3.ds, M3.g, M4.g} differs from net out = {M2.ds, M4.ds}.
  - So M1/M2 and M3/M4 split at round 2.
  - Only fully symmetric pairs are found: fully differential stages, latches.
- So this test is not by itself a non-circular symmetry metric for AnalogGenie-style single-ended amplifiers. We need a relaxed matcher, for example 1-round WL or a gate+source signature, and should report its recall.

**3. `gradeNetlists` collapses grounds: CONFIRMED, and worse than reported.**
- The regexes are at `AC/apps/editor/src/headless/grade.ts:103-104`; `SEARCH_BUDGET = 20_000_000` is at `:111`.
- `key()` (`:262-268`) maps every ground-class name to the single id `"ground"` **regardless of scope**. So a subcircuit-local net matching `vss\w*` or `gnd\w*` (for example `vssa` or `gnd_sense`) merges with top-level 0, not only a top-level VSS.
- Supply nets keep scoped ids. `omitsBodies` (`:321-333`) is as described.
- If we adopt this grader, collapse only exact `0/gnd/gnd!`.

**4. VB `solve_axis`: CONFIRMED.**
- Location: `VB/src/virtuoso_bridge/virtuoso/schematic/exact_geometry.py:367-406`.
- Each component is solved by BFS from roots in sorted order. An inconsistency above 1e-9 raises `ValueError`. The translation is mean(preferred − relative), which is the least-squares fit.
- The audit (`:417-446`) checks X/Y equality, and DX/DY sign only on diagonal edges; it raises "retains N exact coordinate violations".
- **Caveat:** components are independent, and there are no ordering or non-overlap terms. After pin offsets change, devices in different components can collide or swap order without any finding. We need an overlap/order audit after the solve, or to feed the equalities into CP-SAT.

**5. VB partition-bijection verify: CONFIRMED, but the premise that we lack it is stale.**
- Location: `VB/.../schematic/manifest.py:1706-1856`.
  - Split check at `:1791-1797`, merged check at `:1798-1806`.
  - Parameters: `_engineering_number` at `:1631-1653` (f p n u m k meg g t; the suffix is lowercased, so SPICE `M` reads as milli), compared at rel 1e-9 (`:1656-1661`).
  - Pins: inout, port net, occurrence count.
- The reader's premise ("today graph.py answers only isomorphic or not") is true only for main.
- Round 6 already has a name-bound check (`git show origin/archive/round6-refactor:src/n2s/xs/verify.py`; contract at `:1-14`, `compare` at `:57-146`). It uses ONE injective net map with a D/S and R/C/L swap search, and checks models, parameters and ports. Netgen LVS runs as an independent second check.
- So VB adds only its split/merged-at-terminals reporting format and the "verify twice, identical result" rule. It is a refinement, not a missing capability.

**6. Our round-6b headline numbers: CONFIRMED.**
- Source: `paper/r6b/tables/main.tex` and `numbers.tex` on `origin/archive/round6-refactor`.
- Ours: 47/47, DF 0.70, DF_all 0.70, warnings 0.7, crossings 1.5, $1.64, 335 s.
- LLM editor scripting + loop: DF_all 0.70, warnings 1.2, $0.95, 254 s. One-shot scripting: 44/47, DF_all 0.66.
- EEschematic 3/47, DF_all 0.03. ELK 0.22. No-LLM 0.49. Readability preference 15/7/25 (ours/tie/theirs).
- **Facts that matter for the paper and were not reported:**
  - test3 has `TestAlign=0`, `TestAMS=0`, `TestAG=33`, `TestIn=14`, `TestComplex=3`. The final test therefore covers only 2 datasets and 3 complex circuits, so the multi-dataset and by-complexity claims cannot rest on test3.
  - `DFallNoBrief=0.71` is higher than the full system's 0.70.

### Other claims to treat as unsupported
- **ac-rnl-routing, the 198/197/157 counts ("the commit does not say it"):** wrong about the source. The numbers are in commit feaa227's message: "rnl-benchmark against main bc36b85bb: 200 circuits SPICE 198/197/157 and Spectre 196/192/154 on both; Season 1 SPICE 158/155/141 and Spectre 158/154/140 on both; no circuit changes level". "On both" means the same before and after the change, so these are self round-trip regression counts. They are not a measure of drawing quality and must not be cited as accuracy.
- **ac-rnl-routing, "RNL license not checked":** resolved in G1 below. It is MIT.
- **ac-visual-metrics, LABEL_RUN_ON ≈ 8 units:** this is the reader's own estimate.
- **The "non-circular WL symmetry" claim:** see check 2.
- **vb-agent-arch, `claude` CLI flags** (`--strict-mcp-config`, `--max-turns`, `stream-json --verbose`): not verified against the installed CLI.
- **vb-planner, the dogleg pulling a route start off a port occurrence:** the reader's inference, unverified.
- **ours, "AnalogGenie is likely in pretraining":** speculation unless we run a contamination probe.
- **ours, the 213 references:** they are Claude-agent annotations of human figures, and our judges are Claude-family too. Any "reproduces human drawings" claim currently rests on non-human ground truth.

## (b) Gaps the readers missed (filled)

### G1. RNL itself is MIT, not AGPL, so we can adopt the language, not only the ideas
- **Evidence.** `AC/packages/rnl/vendor/rich-netlist-runtime-0.6.0-dev.7d965981.tgz`:
  - `package/package.json` has `"license": "MIT AND CC0-1.0 AND OFL-1.1"` and repository github.com/rich-netlist/rnl.
  - `package/LICENSE` reads "MIT License, Copyright (c) 2026 many-question".
- **What the runtime does (its README).**
  - It is "the same core as the `rnl` command and the desktop viewer".
  - `core.build` returns a Document with "an SVG of each level"; `core.snapshot` gives the editor snapshot; edits are written back into the netlist.
  - It bundles only the 0.2 and 0.3 packages. Canvas supplies 0.4 through `AC/packages/rnl/src/rnl-canvas-package.lock.json`.
  - Only AC's importer and exporter `.ts` files are AGPL.
- **Consequence.** We should emit RNL 0.4 records, not invent the "N2S DL" that ac-rnl-routing §4 proposes. That gives us:
  - an independent third-party checker (RNL4204 wire-net-mismatch, reported at file:line:col) and a renderer;
  - drawings that open in Analog Canvas and the RNL viewer, which reviewers can check;
  - one text form for decompiled official drawings, dev exemplars and diffs.
- **Risks.**
  - The versions are split: Canvas reads only 0.4, while the released tools and Skill teach 0.3 (core 0.5.5) (commit e27adf9).
  - RNL never connects by position, but xschem does. So the position-based xschem re-netlist stays necessary, and that dual check remains our own novelty.
  - The license of the rnl-benchmark corpus is still unchecked.

### G2. The two reference repos are one pipeline: Canvas drawing → VB exact importer
This is the architecture the user is pointing to.

- **AC side.**
  - `AC/eda/virtuoso.py:1-4`: "reuse virtuoso-bridge-lite, never duplicate SKILL or SSH".
  - `prepare_manifest` (`:19-50`) converts `analog-canvas-eda-source-v1` into `virtuoso-bridge-exact-schematic-v1`. It forces ports to `inout` and keeps the original as `sourceDirection`. It rejects `internalNetMarkers` and `sourceExpandedFrom`.
  - `AC/docs/eda-import.md:39-43`: internal supply markers, expanded inverters and unmapped parameters are "rejected, never dropped".
  - `AC/docs/eda-import.md:87-89`: "Offline preflight, native readback, EDA netlist export and electrical equivalence are distinct checks; native acceptance so far covers a few cells per backend, not simulation equivalence."
  - A second backend, Aether (PyAether), uses:
    - a 16-entry (rotation, mirror) → orientation table at `AC/eda/aether_geometry.py:10-27`; rotation 90 maps to R270 because y is flipped, the same convention as `VB/.../exact_geometry.py:24-41`;
    - per-master pin offsets at `:29-39`, e.g. `hes/n_mos_a` D(40,30) G(0,0) S(40,-30) B(50,-10).
- **VB source contract** (`VB/skills/virtuoso/references/schematic-manifest-import.md:39-88`):
  - `instances{id, reference, deviceClass, sourcePosition, sourceTransform{rot∈90ℤ, mirror none|horizontal|vertical|both}, nodes, sourceParameters}`;
  - `sourceGeometry{bounds, portOccurrences, junctions, routes{start, steps}, contacts, localBulkLabels, localBulkShorts, annotationStubs}`, with y down;
  - the process map `{gridUnit, sourceScaleInGridUnits, originInGridUnits, localLabelStubInGridUnits, processes{pinMap, pinOffsets, parameterMap, parameterOverrides}}`;
  - "Never guess a PDK cell name, terminal, offset". Live master pin offsets are audited before any edit.
- **For us.** One editor-neutral drawing, plus a thin xschem adapter whose "process map" is parsed from the `.sym` pin boxes, plus the exact equality solve, plus a staged import verified twice.
  - The same adapter imports official drawings (LTspice `.asc`, xschem/ALIGN, Canvas Gallery exports) into our symbol set, keeping every horizontal and vertical relation exact.
  - An optional Virtuoso backend through VB (MIT) would show the result opens in a designer's flow without our writing any SKILL.
  - VB's manifest JSON is an MIT, exact-geometry interchange format that a real importer already consumes. It is an alternative to RNL.
  - Report preflight, readback, netlist and equivalence as separate columns.

### G3. Human post-edit effort accounting
- **Fixes.** Every change to a Gallery entry's preview records a fix (`AC/docs/specs/community-gallery.md:624-636`):
  - who made it, and the revisions before and after;
  - counts of **devices (instances), wires (routes + junctions) and labels (annotations + drafting text) added, removed or changed**;
  - which open issues of the replaced revision it answers.
- **Reviews.**
  - A review is `pass` or `issue` with flags `{wrong, netlist, loose, ugly, overlap, wiring, incomplete, simple, duplicate, other}` (`:595`).
  - Reviews are blind: a reviewer sees others' reviews only after posting their own (`:604`).
  - A review can carry at most 12 marks, `{side original|redraw, x, y, w, h}` as fractions of the picture (`:616`).
  - "Disputed" means the counting reviews both pass and hold an open issue (`:621`).
- **Arena.** After a "Both bad" vote, the voter is offered "Draw it yourself" starting from either side's drawing (`AC/docs/specs/analog-arena.md:128-140`). The rating logic lives in a private repo (Arcadia-1/chip-arena), so none is available.
- **For us.** Measure designer edit effort to acceptance:
  - Raters fix our xschem output and each baseline's output until it is acceptable.
  - We diff the `.sch` files (instances moved or flipped, wires and labels added or removed) and record the time.
  - DAC reviewers trust this metric for an editable-schematic tool. The fixed drawings also become human ground truth for the 213 Claude-annotated pairs.
  - The current human study has 0 raters.

## (c) Top 5 transferable ideas, ranked

**1. Human-calibrated style targets, plus localized micro-defect checks, with structural gates kept apart from observations (from AC).**
- What to take:
  - the pitch table, expressed in pitches;
  - U, NN and strip;
  - jog ≤ 20, near-row/column misses 1–15, close dots ≤ 10, wire loops, same-net overlap;
  - label word space 4, line space 1, junction dot r+1, owner distance > 80;
  - the `severity / category / gateEligible` scheme, where only structural, gate-eligible errors block.
- **Official drawings:** re-derive each statistic's distribution from our official dev drawings, e.g. P(differential halves 80–120), rail 0.5–0.67 pitch above the top row. That gives "conventions learned from dev data" in checkable form, usable as placer soft terms and as boxed findings for the LLM's look-and-fix step. Recalibrating avoids AC's unsourced numbers from at most about 119 drawings. Fix the twin matcher (check 2) first.
- **DAC:** turns "learned conventions" into a measured contribution, gives human-likeness metrics beyond crossings, and answers Goodhart (observations are reported, never optimized).

**2. Geometry-exact transfer of official drawings (VB equality solver and manifest/process-map contract; the AC→VB pipeline).**
- **Official drawings:** puts the references in our symbol set and grid. Then DF, Procrustes/PCK position error and orientation agreement compare like with like.
  - It also gives an oracle-placement upper-bound arm (the `from_readback` idea, `planner.py:261-330`) and exemplar plans.
- **DAC:** we measure against a reference in the same coordinate system, and the oracle shows how much headroom is left.
- MIT; about 150 lines plus the overlap audit.

**3. Netlist-authority verification with localized blame and a staged install checked twice.**
- What to take:
  - from RNL, partial acceptance per run with `file:line:col` blame;
  - from VB, which source net split at which terminals, which nets merged, and parameter differences;
  - the sequence stage → check → verify → re-check (identical results) → install with backup and rollback.
- **Official drawings:** the LLM can make aggressive arrangement edits toward the official layout while connectivity can never change silently. Each failure names the smallest area to fix.
- **DAC:** a correctness contract beyond anonymous isomorphism. It also adds an ablation of diagnostic granularity: whole-drawing rejection vs per-run vs per-terminal blame.

**4. Label and port rules as falsifiable baselines.**
- What to take:
  - from AC: a distant connection (more than about 4 pitches / ~250 units across empty sheet, or around a block) becomes a label pair on 1–2-grid stubs;
  - from AC: a net entering ≥ 2 pins on one side within about 3 pitches gets one port and a joining wire;
  - from AC: one bias label on an existing gate wire;
  - from VB: the label-everything planner (`VB/.../planner.py:197-203`, `VB/skills/virtuoso/references/schematic-recreation.md:82`);
  - from VB: the random-node regexes as a "never label" prior (`VB/skills/netlist/scripts/check_spectre_netlist.py:34-42`).
- **Official drawings:** the label-vs-wire decision is the most visible difference from an official drawing, and it is scored by label F1.
- **DAC:** places our LLM-chosen labels between two external rule policies. Without this, the "LLM decides labels" claim cannot be falsified.

**5. Benchmark hygiene and a human protocol (AC batch harness plus Gallery review).**
- What to take:
  - a reference self-grade gate (`ungradable` leaves the denominator with a reason);
  - an independent second redraw, with "both mismatches agree" marking the dataset entry suspect;
  - the verdict taxonomy match / notation / error / unclear / figure-only for netlist ↔ official-figure pairs;
  - Wilson 95% CIs with errors and timeouts kept in the denominator (AC drops them; do not copy that);
  - a scripted agent that tests the pipeline with zero model calls, and resume support;
  - blind reviews with flags, ≤ 12 boxes, pairwise votes with "both bad", and fix effort (G3).
- **Official drawings:** makes our Claude-annotated references auditable and produces human ground truth.
- **DAC:** answers the validity attacks: no human raters, Claude-family judges, and leakage.

**Honourable mention: AC's agent transaction design.**
- What it covers:
  - revision guards and atomic batches;
  - refusals that list every bad action, with the obstacle and a clear `via`;
  - `route-net`: trunk plus T-taps, never moves a device;
  - `mirrorOf`;
  - a constant tool list and evidence-labelled results.
- It matters for the xschem MCP server, but the round-6 workbench already covers most of it.

---

# Repository map: Netlist2Schematic, round 2 (main) and the round-6 archive

Everything was read only. Main is at `28e6c614` ("Restore main to the round-2 final state (6ca9248f)"). The round-6 tree is at `origin/archive/round6-refactor` (`d8b6bee1`, 2026-11-16). Rounds 3–5 are on `origin/archive/main-round5`.

Untracked `__pycache__`-only folders sit on main under `src/n2s/{model,xs,engineer,eda,spice,wpi}`. They are gitignored leftovers with no source. This container already has xschem 3.4.4, `/usr/lib/netgen/bin/netgen`, ngspice, the `claude` CLI and ortools 9.15, which is what round 6 needs.

## (1) Round 2 (ANCHOR): architecture, outputs, data, baselines, metrics, numbers, claims

**Output format.** The only deliverable is a draw.io (`.drawio`) file plus PNG/SVG. There is no EDA editor and no xschem, Virtuoso or LTspice writer; a grep of `src/n2s/*.py` for "xschem" finds nothing. Weave's `.asc` is only read, as a baseline. Hierarchy is flattened (`netlist.py:198,235`). Device names, models and parameters are not part of the check.

**Pipeline** (`src/n2s/`, one line per module):
- `netlist.py` (381 lines): SPICE/Spectre parser, flattening, case folding.
- `recognize.py` (223): rails, ports, diff pairs, mirrors, stacks. Internal-net regex at `:59`.
- `agent.py` (338): the LLM "schematic intent".
  - `planner_messages`, then `validate_intent` (`:98`). Only non-generated names may become `label_nets` (`:140`).
  - `realize_intent` / `_realize_intent` with a fallback ladder, `PITCH_LADDER` (`:230`).
  - Fixed selection score at `:181`: `X + 0.2B + 0.001WL + 10(1−C) + 5H + 0.3L + 2e-6·A·n`.
  - `run_agent(..., plan_seeds=3, keep=("label_nets",))` at `:261`.
- `place.py` (505): CP-SAT slot placement. Conventions are hard or soft constraints with weights: ordering 60, axis 40, rails 12, stacks 8, intent 6, vertical span 3, horizontal span 2, ports 2. Islands; gate-side local search.
- `route.py` (426): grid A* router, 4 rounds of PathFinder-style rip-up and reroute.
- `realize.py` (569): symbols, rails, ports, labels.
- `drawio.py`, `symbols.py`, `schematic.py`: emission and re-reading.
- `extract.py` (`:62`) and `graph.py` (`equivalent` at `:61`): the round-2 LVS. It is anonymous device–net graph isomorphism over device kind, pin role and rail class, in strict and no-bulk modes. Names, models and parameters are ignored.
- `pipeline.py:27 evaluate`: serialize, re-read, extract, check isomorphism, check port names, compute metrics.
- `metrics.py`: crossings, bends, label symbols, conventions (`convention_score` `:319`), `reference_agreement` (`:325`).
- `render.py`: CairoSVG rendering. `evals.py`: VLM round trip and pairwise judging.
- `llm.py`: an OpenAI-compatible proxy plus DeepSeek only. The cache and ledger paths are hard-coded server paths (`:21-22`); `datasets.py:14 DATA` is also hard-coded.
- `ablation.py`: the `N2S_ABL` switches.
- `baselines/`: `weave.py`, `elk.py`, `eeschematic.py` (1,538 lines, re-implementation), `llm_direct.py`, `annotate.py` (fair rendering), `masala_reader.py`.

**Final configuration (FINAL = `agent_labels`).** One LLM call (Claude Sonnet 5, temperature 0) chooses only which nets become labels. Placement uses 3 seeds plus the rules default, giving 4 candidates. The best exact candidate by the score is kept. This was chosen by a pre-registered rule (`refine-logs/SELECTION.md`) on AG-dev S–L mean score: labels-only 22.48, roles 23.79, vis 23.98, seeds 25.36, plan 25.54; the gap is 5.8%, above the 2% threshold.

**Drivers.** `scripts/run_bench.py` (sets defined in `load_set`, `:33`) and `scripts/run_evals.py` (VLM round trip and preference). Analysis is `analyze_v2.py` → `results/RESULTS_v2.md`, with tables T1–T11.

**Datasets: 372 netlists** (`data/README.md`):

| Set | Count | How chosen |
|---|---|---|
| AG-dev | 107 | AnalogGenie, seed 0; 30 each of S≤10, M 11–25, L 26–45, plus all 17 XL (46–72 devices) |
| AG-test | 90 | seed 1, 30 per tier S–L |
| ALIGN | 33 | 21 "core" designs (≥6 devices, one per isomorphism class); up to 156 devices; the 978-device design is excluded |
| Circuits-LTSpice | 52 | human-drawn; netlists extracted from the drawings |
| Anonymized | 45 + 45 | nets renamed `n1…`, captions kept |
| Ablation subset | 45 | subset of AG-dev |

The AG dev/test split is disjoint by ID only (`run_bench.py:66-69`, `datasets.py:38 stratified`). There is no topology or family deduplication. ALIGN was seen in round-1 development, so the paper labels it "exploratory".

**Baselines.**
- Weave (official CLI, `31532c9`).
- ELK layered layout (elkjs 0.9.3).
- EEschematic (re-implemented; run on only 15 S + 15 M circuits).
- LLM-direct.
- No-LLM controls: Rules, Rules-BoN (4 seeds), Rules-BoN+L (name-based labels on input/bias/clock nets with fan-out ≥3).

**Metrics.**
- Exactness: strict and bulk-agnostic isomorphism, plus named ports visible.
- Geometry: crossings X, bends B, label symbols Lw, wirelength, area, convention score.
- `ref_agree` on LTspice only: the fraction of device pairs whose left/right and above/below order matches the human drawing, with tolerance 5.
- VLM visual round trip (connection F1).
- VLM pairwise preference (GPT-6-astra, Grok-4.6).
- Cost and runtime.
- Statistics: Wilcoxon with Holm correction, Hodges–Lehmann estimates, bootstrap intervals.

**Headline numbers** (`RESULTS_v2.md`):
- Exactness: all 372 drawings exact.
- Mean crossings, ANCHOR / Weave / ELK:

| Set | ANCHOR | Weave | ELK |
|---|---|---|---|
| AG-test | 4.73 | 29.06 | 52.23 |
| ALIGN core (mean) | 5.33 | 158.4 | 323.4 |
| ALIGN core (median) | 1 | 10 | 18 |
| LTspice | 0.23 | 0.10 | 3.56 |

  Human LTspice drawings have 0.35 crossings.
- GPT-6-astra prefers ANCHOR over Weave in 88/90 and over ELK in 87/90 held-out cases. Grok-4.6 is mostly ties (30/47/8 vs Weave).
- ANCHOR vs Rules-BoN+L crossings on AG-test: 4.73 vs 5.60, Holm p = 1.8e-4. This is the "16%" claim.
- T9: the LLM intent is the selected candidate in only 64–71% of circuits.
- T11 isolated runtime, median by tier S/M/L: 10 / 82 / 131 s (Weave and ELK under 4 s). XL maximum 9,254 s.

**Paper claims** (`paper/sections/*.tex`, IEEEtran 6+1 pages):
- (i) A verified engine: every one of 372 drawings exact.
- (ii) A matched-budget analysis: only the label-net decision helps; geometric hints and VLM critique do not.
- (iii) A benchmark and protocol, with VLM judges "validated against human drawings".
- (iv) 84% / 91% fewer crossings than Weave / ELK.

The human study is prepared but has no responses: `human_study/responses/` does not exist, so 0 raters.

## (2) Round-6 components on `origin/archive/round6-refactor` that could be ported

Scale of the divergence: 143 files and +88.5k lines under `src` + `probe` versus main. `place.py` (+2,798), `realize.py` (+3,010) and `netlist.py` (+2,065) are rewritten.

**Model layer, `src/n2s/model/`** (base 196, client 203, providers 390 lines) plus `configs/models.toml`.
- `ModelRequest`/`ModelResponse`, native tool calling (ToolSpec, ToolCall, ToolResult), `CachedClient` replay by fingerprint, `LedgerClient` JSONL.
- Providers: `ClaudeCodeClient` (`claude -p`, subscription, no key; `run_agent` with an MCP config), `AnthropicClient`, `OpenAICompatClient`, `ScriptedClient`.
- Profiles: `claude-code-opus` (default), `anthropic-opus`/`anthropic-sonnet`, `deepseek-chat`, `openai-compat-proxy`. Keys are referenced only by environment-variable name.
- Imports are stdlib-only, so this ports with near-zero friction.

**Xschem editor layer, `src/n2s/xs/`.**
- `house.py` (855): engine drawing → house xschem symbols plus a Tcl build script.
- `editor.py` (215): headless session — build, apply edit script, save, check re-open, netlist.
- `tcl_lib.py`: batch-safe procs `n2s_move`, `n2s_moveto`, flip, wire, unwire, label, setprop.
- `verify.py` (432): name-bound comparison (devices, kinds, models including bare tokens, every parameter, one injective net map, ports) plus Netgen LVS.
- `read.py`: `.sch`/`.sym` reader.
- `render.py`: render of the saved file, with the `.sch` sha256 embedded.
- `tiles.py`: readable tiles for the VLM at its ~1568 px limit.
- Dependencies: `eda/xschem.py` (1,027), `eda/names.py`, `eda/spice_out.py`, `spice/*`, `engineer/loader.py`.
- Also present: `eda/hierarchy_xschem.py`, `design_hierarchy.py`, `eda/ltspice.py`, and an offline-only `eda/virtuoso*.py`. The Virtuoso part was never validated (`docs/VIRTUOSO_PROTOTYPE.md`).

**Engineering layer, `src/n2s/engineer/`.**
- `analysis.py`: exact brief; recognizer output is labelled as HINTS.
- `plan.py` and `prompts.py:PLAN_SCHEMA`: a device-level floor-plan DSL with per-device col/row/gate/orient/up/left/symbol, plus labels, ports, port_dirs, groups, pairs and spacing. It is compiled exactly into placement, and `fidelity()` reports anything the engine could not honour.
- `checks.py` (1,297): executable house rules, severity error/warn/info, house score.
- `knowledge/house_rules.md` (285 lines).
- `exemplars.py` + `knowledge/exemplars.json`: official drawings from development data as plans. Retrieval takes one per family and never the target's own family. The pool held 211 drawings at the end.
- `session.py`: hash-tied versions. Every version is built by xschem, saved, re-opened byte-identically, netlisted, then name-bound + Netgen checked.
- `ops.py`: plan ops, plus drawing ops that cannot change connectivity.
- `workbench.py`: one tool registry — brief, rules, draw_plan, apply_ops, get_drawing/set_drawing, show, status, finalize, cells, compact, edit_tcl — with budget and `tools.jsonl`.
- `feedback.py`: one version text shared by all drivers.
- `loop.py` (884): arms rules, rules_x2, rules_fix, plan, plan_loop, review, direct(_loop), elk, v2…v5.
- `agent.py`: API tool-calling agent and headless Claude Code over MCP.
- `mcp_server.py` (`.mcp.json` server "n2s"), `cli.py` (`python -m n2s.engineer …`), `.claude/skills/n2s-engineer/SKILL.md` (generated from `prompts.py`).
- `consensus.py` (MBR selection; failed), `design.py` + `cells.py` (preserved hierarchy, cell symbols), `loader.py` (black boxes), `evaluate.py` (DF of saved `.sch`).
- `compact.py`: round-6c band compaction; tested but never evaluated on a test split.
- Parity: given the same plan and ops, the fixed loop and the API agent produce byte-identical versions (`tests/round6b/test_agent_parity.py`).

**DF metric, `src/n2s/designer_fidelity.py`.** It compares against an official-drawing annotation.
- Each layout is normalised by its median nearest-neighbour device pitch.
- Rows and columns are single-linkage clusters, gap `TIE = 0.35` pitch.
- DF = mean of 7 terms: `tau_x_inv` = |Kendall τ-b| on x cluster ranks (mirror-invariant), `tau_y`, ARI of rows, ARI of columns, `pair_recall` (designer's mirror pairs drawn mirrored), `port_side` (thresholds 0.22 / 0.78 of extent), and `label_f1`.
- DF_all scores a failure as 0. `content_free()` gives a random baseline.
- It depends on `wpi/designer_metrics.py` and is only moderately coupled.

**Benchmark, `data/r6_bench/`: 213 netlist + official-drawing pairs.**
- By dataset: ALIGN 39, AnalogGenie 126, AMSbench 8, Image2Net 40.
- By category: amplifier 62, comparator 24, power management 28, RF 21, oscillator 20, switched capacitor 14, hierarchical 14, current mirror 11, filter 7, differential pair 7, digital-like 3, other 2.
- By complexity: simple 65, medium 111, complex 37.
- Split by family and name-free topology hash: dev 22, test 96 (later used as development data), test2 48 (later validation), test3 47 (final). `TEST4_SELECTION.json` exists but was never annotated or read.
- Annotations were made by Claude Opus 5.5 agents and re-checked by a second agent. They are not human ground truth. Specs: `ANNOTATION_SPEC.md`, `TEST3_VERIFICATION.json`.

**Engine dependency (porting cost).** `engineer/engine.py` imports `probe.m3.{designer_search, drawing, unique_search}`, `n2s.search`, `n2s.intent` and the round-4 `realize.py`. The `probe/m3/` folder (25 files) is tracked on the archive but gitignored on main. Porting the engineer layer therefore means porting essentially the whole round-3–6 engine stack, not a small cherry-pick.

**Measured results.**
- Round 6, original test split (96 pairs), `refine-logs/round6/RESULTS.md`:
  - Claude plan + loop: DF 0.71, 96/96 exact.
  - Rules: 0.54. Gap +0.174 [0.135, 0.213].
  - Floor plan alone: +0.167. Review of the rule drawing: +0.104.
  - 2× search: −0.012. Deterministic repair: +0.005.
  - Direct + loop: 65/96 exact, DF 0.75 on those.
  - ELK: 0.21.
- Round 6b, test3 (47 pairs, frozen v4, `paper/r6b/tables/main.tex`):
  - Ours: 47/47 exact, DF_all 0.696, warnings 0.7, $1.64, 335 s.
  - LLM editor scripting + loop: 0.700 (difference −0.003 [−0.037, +0.029], parity).
  - One-shot scripting: 44/47, 0.657.
  - EEschematic: 3/47 exact, DF_all 0.03. ELK: 0.22.
  - Engine alone: 0.492 (the LLM adds +0.205 [+0.15, +0.26]).
  - Behind on RF (0.51 vs 0.66).
- Validation, test2 (v4): 0.688 vs 0.652 (+0.037 [+0.006, +0.070]); complex circuits 0.61 vs 0.54.
- Blind Claude-judge audits:
  - test3, head-to-head vs Script+L: "closer to official" 14/7/26 and "readable" 15/7/25 (ours/tie/theirs). Accepted without rework 31 vs 32.
  - Script finishing vs unfinished: 25/19/3 and 35/9/3; accepted 43 vs 23.
- Pooled components over test2 + test3 (`components_pooled.json`, n = 95):
  - Plan: +0.166 DF.
  - Loop and house rules: −0.58 and −0.72 warnings per drawing, no DF change.
  - Exemplars +0.010, brief +0.004, picture +0.001: all within noise.
  - Consensus: 0.000 DF, +1.11 warnings (failed).
- Weave was never run in round 6 (executing the clone was not permitted).

## (3) Gap list: goal requirement → round-2 status → where round 6 helps

1. **Independent configurable model/API layer; development on the Claude Code subscription.** Round 2: **missing**. `llm.py` needs proxy API credits and hard-coded server paths. Round 6: `src/n2s/model/*` + `configs/models.toml`, ready.
2. **Model access separated from analysis, editing, checks and records.** Round 2: **partial**. `agent.py` mixes prompts, `llm.chat`, realization and scoring. Round 6: three layers, `workbench.py` registry, `feedback.py`, `session.py` records, `tools.jsonl`.
3. **Xschem as editor, operated by the LLM (plan → draw → look → fix → verify).** Round 2: **missing**. Output is draw.io; the LLM makes one decision; the critique loop was discarded. Round 6: `xs/*`, the floor-plan DSL, the review loop, drawing ops, script finishing (`get_drawing`/`set_drawing`), MCP server, CLI and skill.
4. **Conventions learned from development data** (grouping, orientation, mirrored and differential pairs, bias branches, signal and feedback paths). Round 2: **partial**. Conventions are hand-coded in CP-SAT and `recognize.py`, not learned. Round 6: `house_rules.md`, `checks.py`, retrieved exemplars. However, the exemplar and house-rule text showed no DF effect; house rules only reduce warnings. "Learned" remains weak in both rounds.
5. **Preserve devices, connections, models, parameters and hierarchy.** Round 2: **partial**. Connectivity is checked only as an anonymous graph; hierarchy is flattened; names, models and parameters are not verified. Round 6: `xs/verify.py` name-bound + Netgen, `design.py`/`cells.py`/`eda/hierarchy_xschem.py`, `loader.py` black boxes.
6. **Save, re-open, re-netlist and verify after every change.** Round 2: **partial**. The draw.io file is re-read by our own extractor; there is no EDA netlister. Round 6: `session.py`, where every version goes through xschem save, byte-identical re-open, xschem netlist and Netgen.
7. **Ablations.** Round 2: **done** for engine components and LLM configurations (T2, T8). Round 6: component ablations (`paper/r6b/tables/ablation.tex`).
8. **Multiple datasets, dev/test split, no leakage.** Round 2: **partial**. AG split by ID only, ALIGN not held out, no family split. Round 6: `r6_bench` with family and topology-hash split and fresh locked test2/test3. test4 is unused and could serve as a clean final test.
9. **Report by dataset, type and complexity.** Round 2: **partial**, by tier and dataset only, no circuit type. Round 6: `r6b_make_tables.py` → `groups.tex` and `bytype.tex`.
10. **External top-venue baselines.** Round 2: **partial**. Weave (2026), ELK, EEschematic (30 circuits only), LLM-direct. Round 6 adds the Script and Script+L LLM editor-scripting baselines but loses Weave. Both rounds lack Schemato and any commercial netlist-to-schematic flow.
11. **Reproducing the official (human) drawing — the most important value.** Round 2: **missing or weak**. The only measure is LTspice `ref_agree`: ANCHOR 0.595 vs Rules-BoN 0.603, Weave 0.468, ELK 0.500. Round 6: the DF metric and annotated official drawings for 213 pairs. Best result DF_all ≈ 0.70, at parity with LLM scripting, and blind judges prefer the scripted drawings head to head.
12. **DAC-quality paper.** Round 2: **done as a draft** (`paper/main.pdf`, round-2 review in progress). Round 6: `paper/r6b/main.pdf`, titled "An Analog Engineer in the Loop".

## (4) Weakest points of round 2 a DAC reviewer would attack

1. **No comparison with official drawings.** Readability is self-defined geometry (X, B), and the selection score optimizes those same X and B terms, which is circular. On the one human-referenced set (LTspice), arrangement agreement is 0.595: barely above ELK's 0.500, which is about chance for pairwise ordering, and equal to the no-LLM Rules-BoN (0.603, p = 0.34). The LLM adds nothing toward human-like drawings. AnalogGenie Book/Cadence figures and ALIGN official schematics exist but are unused.
2. **Weak correctness contract.** "Exact" means anonymous topology isomorphism. Device names, models and parameters are not checked, and hierarchy is flattened. The round-3 README itself says the round-2 "exact" means only "anonymous topology agreement".
3. **draw.io is not an EDA editor.** There is no xschem, Virtuoso or KiCad output and no simulator re-netlisting. Designers cannot open the result in their flow.
4. **The LLM's role is small and borderline.**
   - It makes one decision (label nets), and the LLM intent is selected in only 64–71% of circuits.
   - Labels are clutter that the X metric hides. X+Lw is worse than Rules-BoN: AG-test 8.88 vs 6.17, ALIGN 16.33 vs 12.57, LTspice 1.10 vs 0.35.
   - VLM judges call ANCHOR vs Rules-BoN a tie (20/60/10).
   - On anonymized netlists the gain disappears without the declared-port rule (AG-dev X 7.84 vs Rules-BoN 7.60).
   - The paper's own conclusion, "geometry from the LLM does not help", undercuts the LLM framing.
5. **Evaluation validity.**
   - No human raters.
   - The VLM judges disagree with each other (Grok-4.6 is mostly ties, and its verdict flips with presentation order).
   - Read-back is weak: Claude Opus reads back exactly in 7% of cases, GPT-6-astra in 32%.
6. **Benchmark leakage and narrowness.**
   - AG dev/test are drawn from the same distribution and split only by ID, with no topology deduplication.
   - ALIGN is not held out.
   - AnalogGenie is likely in LLM pretraining data, and the anonymized sets keep their captions.
   - There is no circuit-type breakdown, and the largest design (978 devices) is excluded.
7. **Weak or partial baselines.**
   - LLM-direct is exact on 4% and EEschematic on 10%, and EEschematic ran on only 30 circuits.
   - ELK is a generic graph-drawing layout.
   - Weave beats ANCHOR on LTspice crossings (0.10 vs 0.23) and bends (6.2 vs 14.0, Holm p = 6.9e-7). Human drawings have 4.8 bends, so ANCHOR draws about 2.9× more bends than humans.
8. **Cost and scalability.** Median 82–131 s for M/L circuits and a 9,254 s worst case on XL, against under 4 s for Weave and ELK.
9. **Novelty.** CP-SAT convention placement plus maze routing resembles classic schematic-generation and placer work; the "LLM decides labels" contribution is thin.
10. **Reproducibility hygiene.** Hard-coded server paths (`datasets.py:14`, `llm.py:21-22`), and a proxy-only LLM path.

**Caveats if round 6 is ported.**
- On test3 it is only at parity with LLM editor scripting (−0.003 DF), and blind judges prefer the scripted drawings head to head (26 vs 14).
- DF references and the judges are both Claude-family.
- Weave is absent, and test3 contains only 3 complex circuits.
- It costs $1.64 and 335 s per circuit.
- Exemplars, the brief and the picture showed no measurable effect, and consensus selection failed.

---

# analog-canvas: what counts as a good drawing and how it is checked

Source root (read-only clone, AGPL-3.0, so we take ideas and numbers only and copy no code): `/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/ext/analog-canvas` (written AC below). Units are canvas units. The grid is 10, a MOS or BJT symbol is 40 tall, and 1 device pitch = 60. Default label font is 15.116 with a subscript scale of 0.76 (`packages/derived/src/style-profile.ts:93-99`).

**Key finding.** analog-canvas has many rules that a program checks, but these are kept apart from the *compactness* targets, which exist only as text for the agent. There is also **no layout-level similarity metric against a human drawing**. Its Razavi "sole visual authority" is used only for symbol artwork and style.

## (1) Measurable layout and readability rules

### A. Agent-facing targets (prose only; nothing in `packages/`, `scripts/` or `apps/` computes them; checked with grep)

`AC/docs/agent/circuit-style-knowledge.md`:

**"Done" has three parts (l.7-21):**
- Topology: `verify` with `expectedNetlist` returns `topology:"equal"`.
- Compact and legible.
- Reads like the source.
- "A drawing that only matches its netlist is not done."

**Source first (l.23-36):**
- The figure decides placement, orientation, signal flow and names. The netlist decides connectivity.
- Measure the figure in device pitches (1 pitch = 60). Widen a local gap; never stretch the whole drawing.
- With no figure (netlist only): main signal path left to right, positive rail above, ground below, repeated parts in tap order, and a visible supply name.

**Pitch table (l.40-51):**

| Between | Spacing |
|---|---|
| Parts stacked on one node | 60 (a 20-unit S–D wire) |
| Parts side by side in a row | 60–80 |
| Differential-pair halves | 80–120 |
| Stage to stage | 100–140 |
| Ports, net labels, names from their pin | 20–40 |
| Ground below its terminal | 30 |
| Supply rail above the top row | 30–40 |
| Rail end past its outermost tap | 20 |

**Supplies (l.53-61):**
- One rail per supply net, fed by one marker or port.
- The marker must sit on a rail tap or short feed wire that is really connected. A detached VDD symbol does not count.
- Rail geometry and printed names do not join pins. Check net membership.
- Keep the reference's distinct supply and ground nets.

**Clearance (l.62-65):**
- Reserve the full text box, subscripts included.
- At least 10 from unrelated wires, symbols and text; aim for 20 beside supply rails.
- Fix by moving the label or widening the pitch in steps of 10–20. Never shrink text or add a long label lead.

**Long wires (l.66-70):**
- Feedback and return paths run 30–40 outside the outermost part.
- A connection longer than about 4 pitches (~250) across empty sheet, or around another block, becomes a net-label pair (a "distant connection").

**Unshown circuitry (l.71-72):** bias circuits and the transistors inside a block sit 80–120 away from the main drawing.

**Self-check (l.73-77), "targets from human-drawn Gallery circuits":**
- Area utilisation: `U = N_parts·3600 / ((Δx_origins+80)·(Δy_origins+80))`.
  - Required ≥ 0.36, target about 0.45; below 0.40 "reads loose".
  - "Cells count separately" is ambiguous.
- Nearest neighbour ≤ 55. The doc does not say whether this is the mean, median or maximum of the origin-to-origin nearest-neighbour distance.
- Strip ratio: no strip longer than 3.5× its width, i.e. bounding-box `max(w,h)/min(w,h) ≤ 3.5`.

**Structure defaults (l.87-105):**
- Differential pair: left/right symmetric with corresponding pins aligned; shared tail drawn as a T-join.
- Current mirror: adjacent branches; the reference gate faces inward.
- Common-source stage: gate toward the input.
- Tail source: below the pair with a centred drop.
- Transmission gate: one parallel group.
- Compensation: has its own return corridor.
- Wiring shapes: Direct, T-join, Trunk + taps, Local closure, Separate return, Body tie.
- Folded cascode (l.110-204): the input pair sits beside the two stacks, not between them. There are recommended and not-recommended SVGs.

**Labels (l.224-246):**
- Bias: one bound label on the middle or end of an existing gate wire, with no extra stems.
- If the same net enters ≥2 pins on one side within about 3 pitches, draw one port and a short joining wire. Repeat a port only on different sides or blocks, or where the joining wire would cross other wiring.
- Distant connections get matching labels on short stubs.

### B. Code-computed diagnostics

**Diagnostic schema** (`packages/derived/src/visual.ts:58-69`): every finding has `severity`, `category` (structural or observation), `confidence` and `gateEligible`.
- Only structural, gate-eligible findings that are errors (or a configured code) ever block (`isVisualDiagnosticGateFailure`, l.1343-1362).
- The spec says visual observations "never automatic layout objectives" (`docs/specs/visual-language.md:124-130`).

**`diagnoseVisualQuality` (`visual.ts:905`)**

| Code | Rule | Severity / gate |
|---|---|---|
| UNPLACED_INSTANCE | Instance has no placement | warning / gate |
| UNRESOLVED_SYMBOL | Symbol cannot be resolved | error / gate |
| SYMBOL_OVERLAP | Overlap box = ink bounds +1 pad, trimmed at the outermost visible pins (l.397-430), so parts meeting pin to pin do not overlap. Exact power-pin contacts are exempt. Union-find clusters (l.987-1010). | warning / not gate |
| LABEL_OVERLAP | Label ink boxes intersect (capitals to subscript ink, not the line box), clustered | warning / not gate |
| SHORT_SEGMENT | Manhattan length < grid (10), first per route | warning |
| AMBIGUOUS_JUNCTION | Junction lies on a route of another net | error / gate |
| TERMINAL_ON_FOREIGN_ROUTE | Pin contact lies on another net's route | structural warning, not gate (8 published drawings use this idiom; l.1183) |
| CONSTRAINT_VIOLATION | User constraint violated | warning / gate |
| OUTSIDE_PAGE | Object extends past page bounds | warning |
| WIRE_THROUGH_SYMBOL | Segment meets the instance box inset by 1.5 (`WIRE_THROUGH_INSET`, l.836) | warning; if the wire runs back across its own part: info (850 cases in the Gallery, l.628) |
| ROUTE_OVERLAP | Collinear overlap of two routes on the same net | warning |
| TERMINAL_DEPARTURE | Sign of the departure direction vs the pin's outward vector. Backward → info. Side departure is reported only for 1-pin symbols with a single route end there. Narrowed because 1,300 of 1,860 earlier findings were ordinary drafting (l.730). | info |
| DRAWING_OCCLUSION | A filled body covers ink (`drawing-occlusion.ts:258`) | info |

**`diagnoseLabelClearance` (`packages/derived/src/label-clearance.ts`)**
- **LABEL_CLEARANCE** (l.431-506). The label ink box is struck if any of these holds:
  - it intersects a part's ink box (padded 1);
  - it is within 4 horizontally (`LABEL_WORD_SPACE`, l.41) or 1 vertically (`LABEL_LINE_SPACE`, l.43) of another label;
  - a wire segment crosses the box (Liang–Barsky clip, l.680);
  - it is within `junctionRadius + 1` of a junction dot (l.154-185; rails excluded).
  - Free text struck by a wire is reported too.
- **LABEL_OWNER_DISTANCE**: rectangle gap to the owning part > 8·grid = 80 (l.318) → info.
- **LABEL_RUN_ON** (l.578-660): two different parts' names or values on one row read as one string.
  - "One row" means vertical overlap ≥ ½ of the smaller height.
  - Flagged when `0 ≤ gap < width of the digit "0"` at label size (~8 units at the default font; my estimate).
- **enclosedAt** (l.257-301), used by the label placer: a label counts as boxed in if rays cast in 4 directions each hit a wire within (half-box + 3·grid), allowing at most one hit on a part body.

**Label placement constants** (`instance-label-placement.ts`):
- Ink-to-artwork gap `INSTANCE_LABEL_GAP = 4` (l.465).
- Name/value row offset = `ceil(1.2·font/grid)·grid` = 20 (l.61-66).
- Taller rows for W/L fractions (l.97-119).
- Side order: right, left, bottom, top (l.40-45).

**Crossing hops** (spec only, `visual-language.md:28-36`):
- A 4-unit semicircle.
- Only ≥ 8 from the horizontal run's ends, 4 inside the vertical run, and away from contacts.
- Rails never hop.

**Reviewer "Auto check"** (`apps/editor/src/layout-check.ts`): "what a reviewer keeps finding by eye".

| Check | Rule |
|---|---|
| jog | A middle segment between two runs in the same direction with length ≤ `JOG = 20` (l.44, l.148-165) |
| near-column | Same family and same rotation, dy ∈ [40,160], dx ≤ 40, nearest pin-column miss ∈ [1,15] (`MISS`, l.50, l.346-354) |
| near-row | dx ∈ [40,200], dy ≤ 40, pin-row miss ∈ [1,15] (l.355-362) |
| dots-misaligned | Branch dots (≥3 route ends): dy ∈ [1,15] with dx ∈ [20,200], or the transpose (l.203-213). A 20 offset counts as deliberate house style. |
| close-dots | Same-net branch dots ≤ 10 apart (Manhattan) (l.52, l.192-200) |
| wire-loop | Union-find over each net's route endpoints; a route joining two points already joined (l.216-240) |
| overlapping-wires | Same-net collinear overlap |
| asymmetric-pair | Twins found by 6-round Weisfeiler–Lehman colour refinement on the device–net graph (`apps/editor/src/netlist-match.ts:314-367`: colour classes of exactly 2, devices on identical nets excluded). For MOS/BJT twins with row offset ≤ `TWIN_ROWS = 40`: flagged if not level, or not mirror images (same rotation, exactly one flipped) (l.410-438). |

**Submission gate** (`packages/derived/src/submission-gates.ts`): fails on any ERC error, on floating endpoints (`ERC_UNCONNECTED_PIN`, `FLOATING_GATE`, `BULK_UNRESOLVED`), or on fewer than 2 instances. The ERC set has 32 codes, among them `ERC_OVERLAPPING_NETS` (two nets along one line read as shorted) and `ERC_TOUCHING_NOT_CONNECTED`.

**Batch grading** (`docs/agent/batch-drawing.md:31-46`):
- `gradeNetlists` uses device–net graph isomorphism and ignores names.
- Ground and supplies are fixed classes. Two-terminal ends are interchangeable, as are MOS drain and source.
- Bodies count unless one side omits them.
- A second independent agent redraws mismatches. If both mismatches are isomorphic ("agreed"), the dataset is marked `datasetSuspect`.

## (2) The Razavi reference set

**Contents**
- `fixtures/visual-reference/razavi-reference-v1/manifest.json` declares `"visualAuthority":"sole"`.
- The main asset is `razavi-six-panel.png` (1204×794, SHA-256 pinned): six small Razavi MOS circuits (a)–(f), stacks with a V_X/I_X test source.
- Also:
  - 6 supplemental rasters (capacitor, current-port, VDD, Data Converters Figs 21.38 and 21.33, transconductance block);
  - 24 `vectorEvidence` PDF extracts (Data Converters Figs 16.2(c), 16.8, 20.54; Figs 8.26, 13.48, 15.21; logic gates; BJT; transformer; T-coil; …), each pinned by PDF hash, page, figure and a raster witness;
  - 16 measured geometry JSONs (e.g. `mos-geometry.json`: `pixelsPerLogical` 1.72, `originPx`, pins, gate bars, channels, leads, arrow);
  - `fidelity-targets.json` with **38 symbol targets** (nmos/pmos 3- and 4-terminal, sources, ground, R/L/C, op-amps, switches, diodes, BJT, logic gates, flip-flop, delay cell, 3 signal-flow blocks, and formal port/wire/current-arrow).

**What "sole authority" means** (`docs/specs/razavi-visual-contract.md:21-39`):
- It governs geometry, strokes, node and interface treatment, arrows, typography and annotations.
- VSS files, old generators and candidate renders are never evidence.
- Missing coverage stays unreviewed. Hash mismatches block. Windows derived from candidates are rejected even if IoU improves (l.171-179).
- Pins sit on the 10-unit grid.

**Scope: symbols, not layouts.** The calibration README says the tool "does not restore the retired circuit/formal-scene calibration path." Full scenes are covered only by renderer golden SVGs (`fixtures/visual-golden/`, 5 files), which are regression tests, not similarity to a human drawing.

**Symbol similarity metric** (`scripts/lib/razavi-fidelity.mjs:188-366`, `scripts/lib/png-io.mjs`):
- Crop the reference at the recorded origin with subpixel position kept, and rasterise the symbol at the same scale, rotation and origin. Footprints must match.
- **Binary IoU**: binarise with luminance < 160; IoU = |R∩D| / |R∪D|. Also reports miss and extra pixel counts.
- **Soft IoU**: ink = 1 − L/160 below the threshold, else 0; score = Σmin / Σmax.
- **Registration lift**: best IoU over shifts of ±2 px, minus the unshifted IoU.
- **Edge-shell ratio**: share of disagreement pixels within 2 px (8-neighbour BFS) of the *other* mask's ink.
- **Verdict**: shell < 0.5 → "geometry", > 0.7 → "anti-alias", otherwise "marginal".
- IoU is "a relative regression signal". Approval needs a human look at the spatial diff and the formal render.
- `text-fidelity-diff.mjs` ranks font candidates by best-shift IoU over 5 math labels.

**Human comparison** (`docs/specs/community-gallery.md:483-600`):
- `/datasets` sets each dataset's original figure beside the analog-canvas redraw (AnalogGenie with 1,029 circuits, CircuitThink, AMS-Net, AnalogRetriever, Image2Net).
- Netlist verdicts: match / notation / error / unclear / figure-only.
- `/review` is a blind review that names a verdict `pass` or `issue` with flags: `wrong`, `netlist`, `loose`, `ugly`, `overlap`, `wiring`, `incomplete`, `simple`, `duplicate`, `other`. Reviewers can draw up to 12 boxes. The Auto-check counts are shown alongside.
- Chip Arena (`docs/specs/analog-arena.md`) runs pairwise "Battles" between two drawings with a "Both bad" vote.

## (3) Review checklist and how the agent looks at renders

**Checklist** (`circuit-style-knowledge.md:248-264`): render the whole drawing **and each dense group at a readable scale**, then check:
1. Label boxes, subscripts included, meet the clearance rule, especially near both rails.
2. Shared bias wires carry only the labels and leads they need.
3. Every supply marker visibly feeds its network, with net membership checked separately.
4. Transmission-gate refs and complementary controls are distinct.
5. No overlapping parts, and no wire through a symbol or an unrelated pin.
6. Names typeset like the source.
7. The source's arrangement is recognisable at a glance.
8. Nothing is parked far away, and no wire crosses empty sheet.
9. No same-named ports within a few pitches on one side.

Then "fix and re-render, at most two rounds", and report what is left as unresolved rather than calling the drawing finished.

**Other instructions:**
- `shared/diagnostics.md:22-25`: "Zero findings does not prove readability". Fix the smallest responsible area, and never add a junction just to silence a warning.
- `workflow.md:34`: completion evidence must include a formal render of the changed area.
- `mcp/tools.md:301-303, 411-416`: check critical connections, labels, junctions and pin landings in the render. Export a PNG with `includeReview` and use `bounds` crops for detail, a new path per revision.
- `canvas-review/SKILL.md`: report `review_delivery`, covering the source version, incomplete cells, comparison status, differences and unresolved issues.

## (4) What to adopt, and what is new for the paper

**Adopt as checker rules.** Reimplement in Python from the rules, not the code. We already have crossings, bends, `label_wire_syms`, symmetry and `ref_agree` (`src/n2s/metrics.py:121-347`).

1. **Compactness triple: U, nearest neighbour, strip ratio.** Normalise by device pitch (U uses 1 pitch² per part plus 1.33 pitch of padding; NN ≤ 0.92 pitch). Recalibrate the thresholds on our *official dev drawings*, the same way they derived theirs from human Gallery drawings. This replaces our raw `area_per_dev` and `aspect`.
2. **Alignment micro-defects** from `layout-check.ts`: jog ≤ 1/3 pitch, near-row and near-column misses of 1–15, misaligned dots, close dots, wire loops (connection drawn twice), same-net collinear overlap. They are cheap to compute and say exactly where the problem is, which suits our "look → fix" loop.
3. **Twin detection by WL colour refinement**, then the "level + mirrored" test. Because it does not depend on our recogniser, it makes the symmetry metric non-circular.
4. **Label rules:** run-on (gap below one digit width on the same row), owner distance > 8 grid, junction-dot proximity (r + 1), word space 4 and line space 1, and the enclosed-label ray test.
5. **Wiring rules:** terminal departure (backward, or side entry to a 1-pin symbol), segments shorter than 1 grid, a terminal on another net's route, and ambiguous junctions as a gate error. Different-net collinear overlap becomes an ERC gate rule.
6. **Supply rules:** marker connected (not detached), one rail per supply net, distinct VDD/VSS nets kept, ground 0.5 pitch below its terminal, rail 0.5–0.67 pitch above the top row, rail end 1/3 pitch past the outermost tap.
7. **Severity, category and gate scheme.** Only structural checks gate; observations are reported but are never the objective. Say this in the paper to answer the Goodhart concern.
8. **Grading and dataset hygiene:** isomorphism with D/S interchange and supply classes, plus a second independent drawing to flag suspect references for benchmark curation.
9. **Rule-based label baseline.** Implement "net becomes a label if the wire would be longer than ~4 pitches across empty sheet or around a block; one port plus a joining wire for same-side entries within 3 pitches" as a baseline label policy (**Canvas-Rules-Label**). Compare it with our LLM label decision; it is a sharp ablation for the ANCHOR claim.
10. **Human study coding:** use their flag taxonomy and boxed marks, blind reviews, and a pairwise vote with a "both bad" option.

**New for the paper.** analog-canvas has no layout-level similarity metric against an official drawing, so a quantitative **official-drawing fidelity suite** is a real contribution:

| Metric | Definition |
|---|---|
| Device correspondence | Build it by WL refinement when names differ (as `matchDevices` does). |
| Order agreement | Kendall τ on the x and y ranks of devices, extending `ref_agree`. |
| Row/column grouping | Adjusted Rand Index of row and column clusters, tolerance 1/3 pitch. |
| Orientation agreement | Same rotation/mirror up to symbol symmetry, e.g. MOS gate side. |
| Position error | After a scale + translation Procrustes fit: mean displacement in pitches, and PCK@0.5 pitch. |
| Label-decision agreement | Precision, recall and F1 of the set of nets drawn as labels versus the official drawing, plus port-side agreement. This is our core innovation. |
| Compactness ratios | U, NN and aspect of ours divided by the official drawing's. |
| Pixel similarity (secondary) | Soft IoU and chamfer distance of the aligned rasters, with a ±k px shift search and an edge-shell ratio to separate geometry errors from rasteriser noise. Note that analog-canvas retired scene-level IoU as fragile. |

Validate the suite by correlating it with the blind human preferences we collect.

---

# analog-canvas: agent tooling, verification, evaluation, import layout

Root: `/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/ext/analog-canvas` (AGPL-3.0: we can reuse ideas, rules and numbers, but must re-implement any code in Python). It is a shallow clone with 50 commits; HEAD is `ab2b0ea` (MCP 0.17.118). I only read files; I ran nothing.

## (1) Agent tool surface and edit/transaction model

**Circuit resource.** It has exactly four operations: `capabilities`, `snapshot`, `transact` and `render` (`docs/specs/agent-api.md:13-35`, `docs/agent/tool-behavior.md:1-11`). File, Simulation and Project are separate resources.
- Snapshot projections:
  - `bootstrap` and `state` (revision, counts)
  - `geometry` (up to 64 objectIds; `textBounds` gives label glyph boxes)
  - `pins` (up to 64 instanceIds; returns pin landing, `netId`, `outward` and bulk)
  - `full`
- A `transact` call carries **exactly one** payload form: `edits`, `structureEdits`, `wireIntent`, `semanticIntent`, `command` or `actions` (`tool-behavior.md:18-26`).

**MCP tools.** The one-line help for each tool is in `docs/agent/mcp/tool-help.json`. The focused tools are thin projections of `apply_actions` and use the same GUI planner (`apps/mcp-server/src/focused-tools.ts:28-171`). They were split so that each tool's schema stays under the host's **5,000-byte declaration budget** (comments at `focused-tools.ts:~87,~103,~137`).

| Tool | Actions |
|---|---|
| `circuit_place` | `place-component`, `place-cell`, `place-existing`, `add-power-rail`, `set-mos-bulk-default` |
| `circuit_wire` | `connect` (`via`, `routingMode` orthogonal/octilinear/free, `cornerOrder`), `disconnect` (incl. `noConnect`) |
| `circuit_transform` | `move`, `rotate`, `mirror`, `set-orientation`, `arrange`, `detach-move`, `extend-power-rail`, `set-cell-symbol-pins`, `set-cell-pin-order`, `set-cell-symbol-size` |
| `circuit_selection` | `transform`, `copy`, `align`, `couple-inductors`, `set-cell-symbol-artwork` |
| `circuit_view` | `focus` (fit-document, select, highlight-net). Never edits; adds no revision and no undo entry |
| `circuit_text` | `add-label`, `edit-text`, `annotate`, `move-annotation`, `set-net-label`, `arrange-labels`, `apply-label-preset` (textbook) |
| `circuit_properties` | `set-reference`, `set-property`, `set-model`, `set-terminal-net`, `set-instance-display`, `set-display-alias`, … |
| `apply_actions` | All of the above, plus `route-net`, `delete`, `delete-selection`, `reset-placement`, `clear-drawing`, `reset-cell`, `undo`/`redo` and hierarchy commands (`create-cell`, `flatten-instance`, `cell-from-selection`, …) |
| Other tools | `advanced_transact` (typed-edit escape hatch), `inspect` (document parts/full, object, pins, geometry, activity, trace), `search`, `verify`, `render` (SVG image block plus revision, sha256, byteLength), `describe_tool` (lazy exact schema by tool, operation or JSON pointer), `import_file` (open-local, stage-spice, import-cell), `export_file` (svg/png/project), `review_delivery`, `netlist_code`, `project_code`, session tools, simulation tools |

**Authoring semantics worth copying** (`docs/agent/shared/authoring.md`):
- **Normal path:** place → read selected pins → wire → review the render → fit the view (`:22`).
- **Orientation:** a pin offset rotates clockwise, then mirrors: (x,y)→(-y,x) at 90°, (-x,-y) at 180°, (y,-x) at 270° (`:17-21`).
- **Caller-chosen ids:** `place-component` takes an `id` chosen by the caller. The receipt's `placed` lists `{id, reference, symbol}`, so wiring needs no read-back (`:36-54`).
- **`pinAnchor`** places a part by its pin landing; an unreachable target is refused with the nearest reachable landing (`:92-96`).
- **`mirrorOf {instance, x|y}`** places the exact mirror image of a part about a line, for differential pairs. It explicitly "adds no symmetry constraint" (`:97-102`).
- **Wires are drawn like a person draws them.** They never pass over another net's pin, through a part (including their own) or along another net's wire. A refused `via` returns the obstacle, the two points between which the wire meets it, and a clear path as `via` points (`docs/agent/mcp/tools.md:65-75`, `authoring.md:425-431`).
- **`route-net`:**
  1. Draws one trunk between two aligned pins with nothing between them, or uses a given `trunk`.
  2. Joins every other component at its cheapest point with T-junctions, using an L, a short lead, or a detour along a free row or column.
  3. If any wire has no clear path, the whole operation is refused and the obstacle is named.

  It is "not an autorouter: it moves no device" (`authoring.md:433-446`).
- **Distant nets:** connect the pin to an open point one or two grid steps out, then `add-label` with the net's name. Same-named nets in a Cell are one net (`:448-460`).

**Transactions, revisions and receipts:**
- **Revision guards:** every edit carries `expectedRevision`; structure edits also carry `expectedStructureRevision`. Rejection of a stale revision is the concurrency boundary. Never replay an outdated edit; refresh and re-plan (`tool-behavior.md:18-31`, `api-usage.md:57-74`).
- **Atomic batches:** a batch is all or nothing and is one undo. It is not limited by any count of actions, only by bytes, 8192 edits per Document and 256 structural edits per transaction (`authoring.md:463-477`). Undo and redo share the editor's single Project history (`tools.md:95-101`).
- **Dry run:** `dryRun:true` does not advance the revision and may return `proposedRevision`. To commit afterwards, send a **new** requestId and transactionId with the same expected revision. After an uncertain response, retry the **identical envelope**; a requestId is reused only for an exact-payload retry (`api-usage.md:67-74`).
- **Receipt contents** (`docs/agent/response-semantics.md:7-17`):
  - `revision`
  - `diff.changedObjectIds`
  - `resolvedRoutes` (normalized polylines)
  - error and warning counts
  - `unwiredPins` (count of `MISSING_PIN_NET` errors, expected mid-drawing)
  - stage names (compile, commit)
- **Refusals:**
  - `ACTION_COMPILE_FAILED` lists **every** refused action with `actionIndex`, `actionKind` and `dependsOn` (pointing at the failed placement).
  - `ACTION_BATCH_NOT_ATOMIC` returns `calls`, the split to send instead.
  - `INVALID_TOOL_INPUT` gives, per issue, the path, the code, the allowed keys/values, and min/max (`tools.md:19-24`).
  - The recovery table by cause is at `response-semantics.md:20-31`.
- **Response contract** (`docs/agent/shared/diagnostics.md`, last section):
  - A refusal names the cause, the object in the way and a concrete next step.
  - A success returns what the next call needs.
  - A change that changed nothing returns `applied:false` with `NOTHING_CHANGED`.

**Headless/local mode** (`docs/agent/local-workspace.md`):
- `analog-canvas-mcp --local <dir> [--new --reference x.sp --process sky130]` serves every MCP tool over one `<dir>/project.icproj.json` with no browser.
- Each change rewrites the file atomically. A `.lock` file holds one process per workspace; SIGINT/SIGTERM write the file and release the lock.
- `--http <tool>` runs one tool with JSON on stdin; `--http batch` runs one call per JSON line.
- `export_file` writes SVG and PNG (resvg, 3×).
- `render` returns the formal SVG.
- `netlist_code {"action":"read"}` returns the netlist.

## (2) Verify contract and batch harness

**There are two different comparators.**

**(a) MCP `verify` with `expectedNetlist`** (`tools.md:156-191`, `packages/spice/src/comparison.ts`) is a **name-based** structural comparison.
- Devices pair by card name, then by Reference (`XM1` pairs `M1`).
- It compares ports, targets, literal parameters, scope and endpoint membership. Internal net names are ignored.
- It recurses into child Cells without flattening.
- Difference kinds (`comparison.ts:11-23`):
  - TOPOLOGY: `interface`, `device`, `target`, `declaration`, `connection`, `scope`
  - DETAIL: `port-order`, `binding`, `parameter`
- Result fields: `status` and `topology`, each `equal|different|inconclusive`.
- Each check can be switched off: `compare:{portOrder|bindings|parameters|declarations:false}`.
- Parameters compare as exact decimals after SPICE scaling.
- At most 200 differences are listed, with a truncation flag.
- A port-order difference comes with a `fixes` entry holding a ready-made `set-cell-pin-order` action.
- `verify` also returns up to 10 `information` findings (`MOS_BODY_DEFAULT_SUPPLY`, `MOS_BODY_OTHER_SUPPLY`) (`tools.md:116-121`).
- The house definition of done is: run `verify ... details:true` until `topology:"equal"` (`docs/agent/circuit-style-knowledge.md:7-21`).

**(b) `gradeNetlists(actual, reference, {body, sourcePolarity})`** (`apps/editor/src/headless/grade.ts:587-689`) is **name-insensitive** and is used for batch grading.
- **Parsing:** both sides go through the SPICE compiler. AnalogGenie-style structural Spectre is converted by `structuralSpice` (`:744-849`). If the first line is not a comment, the text is also parsed with `*\n` prepended and the parse with more instances wins (`:540-555`).
- **Hierarchy** is flattened (max depth 64, max 20,000 devices).
- **Net classes** (`:103-115`, `:262-268`):
  - Ground is `/^(?:0|gnd\w*|[ad]gnd\w*|vss\w*|[ad]vss\w*|ground)!?$/i`, and **all ground spellings collapse into one node**.
  - Supply is `/^(?:[ad]?vdd\w*|[ad]?vcc\w*|vee\w*|vpwr)!?$/i`. Supply nets stay **distinct nodes** but are coloured "supply", so a supply maps only to a supply.
  - Caveat: VSS merges with 0, and VEE counts as a supply.
- **Device kinds:** a device's type is its kind. A `.model` type declaration wins; otherwise the kind comes from the name (`pfet|pmos|pch` → pmos, `nfet|nmos|nch` → nmos, `pnp`, `npn`).
- **Terminal roles:**
  - MOS D and S both become `ds` (strictRole keeps them apart); B is a body.
  - BJT S is a body.
  - R, C and L ends are interchangeable (`t`); so are V and I source ends unless `sourcePolarity` is set.
  - Varactor `g1`/`g2` become `g`.
- **Graph** (`graphOf`, `:341-372`): bipartite device–net. Each device-to-net edge is labelled with the sorted `+`-joined multiset of roles, which encodes diode connections and B=S ties.
- **Body rule "auto"** (`:321-333`, `:632`): bodies are ignored if **either** side omits them. "Omits" means every body is unwritten or sits on its conventional rail (n-channel on ground, p-channel on a supply). `compare` and `ignore` force the choice.
- **Isomorphism** (`:380-480`):
  1. Joint colour refinement (1-WL) over both graphs, checking at each step that colour counts balance.
  2. Individualisation of the smallest non-singleton class, then backtracking.
  3. Exact verification of the final bijection.
  - Search budget: `SEARCH_BUDGET = 20,000,000` node visits; exceeding it sets `budgetExceeded` and `exact=false`.
  - A test proves it separates one 6-ring from two 3-rings, which 1-WL alone cannot (`grade.test.ts:151-185`).
- **Outputs:**
  - `mode:"strict"` if the graphs are also isomorphic with D/S held apart and bodies compared; otherwise `"lenient"`.
  - `bodiesOnly` is set when bodies are the only difference.
  - `exact` additionally requires zero compile errors and zero unread statements on both sides (`:686`).
- **Partial credit:**
  - `deviceTypeF1` is the multiset F1 of device types.
  - `connectionF1` is the multiset F1 of "connections": every unordered pair of terminal roles on an ordinary net (`nmos.g~nmos.ds`; C(n,2) for identical roles), `type.role@ground|supply` for rail terminals, and `type.role@open` for a lone terminal.
  - F1 = 2·shared/(|A|+|B|) (`:482-538`).

**Batch harness** (`scripts/draw-batch.mjs`, `docs/agent/batch-drawing.md`):
- **Manifest:** JSONL with `{id, image|figure, reference (path or inline), name, instructions}`.
- **Per task** (`attempt`, `:527-610`):
  - Creates `DIR/<id>/` holding an empty `main` Cell and `reference.sp` (plus `reference.scs` for Spectre).
  - Copies the image to `input.<ext>`.
  - Writes `mcp.json` (`{"mcpServers":{"analog-canvas":{command,args}}}`, `:218-226`) and `prompt.md` (`:346-363`).
- **Agent command:** run through the shell with the prompt on stdin. The reference invocation is `claude -p --output-format json --mcp-config {mcpConfig} --strict-mcp-config --allowedTools "mcp__analog-canvas,Read"` (`batch-drawing.md:10-14`).
  - Placeholders `{dir} {id} {image} {reference} {mcpConfig} {prompt} {role} {bundle} {cwd}` are shell-quoted; the same values are exported as `ANALOG_CANVAS_BATCH_*` env vars.
  - Timeout defaults to 900 s. On timeout the whole process group gets SIGTERM, then SIGKILL 5 s later, and the drawing is **still graded**.
  - The last 8 MB of stdout are kept.
  - `parseUsage` reads Claude's result object (`total_cost_usd`, `num_turns`, `duration_ms`, token usage) or Codex `turn.completed` events (`:232-286`).
- **Reference self-check** (`loadReference`, `:450-471`): the reference is graded against itself. If that is not exact, or the reference has compile problems, the task's outcome is `ungradable`.
- **Collection** (`collect`, `:473-525`):
  1. Renders `figure.svg`.
  2. An empty top Cell gives `blocked` ("Nothing was drawn"); a netlist export that is not ready also gives `blocked`.
  3. Writes `netlist.sp`.
  4. Runs `gradeNetlists`.
  5. Also runs the name-based `compareNetlists` with portOrder, parameters, bindings and declarations off, recorded as `byName`.
- **Second agent:** runs only when the first outcome is `mismatch`, `blocked` or `error`, and the reference is readable. It redraws independently in `DIR/<id>/second/`, optionally with `--second-instructions`. The two drawings are then graded against **each other** (`firstVsSecond`) (`:612-669`).
- **Decision table** (`decide`, `:311-344`):

| First | Second | Path | Accepted |
|---|---|---|---|
| match | — | `first` | first |
| no-reference | — | `unchecked` | none |
| ungradable | — | `review` | none |
| mismatch/blocked/error | none | `review` | none |
| any | match | `second` | second |
| mismatch | mismatch, isomorphic to the first | `agreed` | first; `datasetSuspect=true` ("the reference may be wrong") |
| anything else | anything else | `review` | none |

- **Outputs:**
  - `verdict.json` per task.
  - `review-queue.jsonl`.
  - `summary.json` (`summarize`, `:710-790`) with: outcome counts, exact rate with a **Wilson 95 % interval** (z=1.95996, `:289-299`), accepted rate, datasetSuspect count, mean F1s (first attempt only), cost, tokens, agent seconds, and per-task rows.
- **Resume:** `--resume` skips tasks that already have `verdict.json`. A half-finished task directory is moved to `.interrupted/<id>-<stamp>`. An existing batch is refused without `--resume`.
- **Scripted agent:** `scripts/lib/draw-batch-script-agent.mjs` draws known circuits so the pipeline can be tested with no model.
- **Accepted-drawing export:** `scripts/gallery-import-batches.mjs:226-240` exports only accepted drawings. Suspect ones are left out unless `--include-suspect` is passed, and `left-out.json` records why each was excluded.
- **Biases to avoid when we copy this:** the "graded" denominator counts only first outcomes in {match, mismatch, blocked}, so `error` runs drop out of the exact rate. "Accepted" also includes acceptances that are only `agreed` (dataset-suspect), so it is not an accuracy figure.

## (3) Evaluation data and results

**Held-out fixtures.** Three topology-only, hierarchical SKY130 netlists, all with frozen interfaces and pin order:

| Fixture | Contents |
|---|---|
| `netlists/phase-9-heldout-flash-adc-4bit` | 16-resistor ladder + 15 × 9-MOS `flash_cmp` = 135 MOS + 16 R |
| `netlists/phase-9-heldout-chopper-afe-8ch` | 8 × 18-MOS `chopper_channel` = 144 MOS |
| `netlists/phase-9-heldout-differential-ring-8stage` | 8 × 14-MOS `differential_delay_cell` = 112 MOS |

Their READMEs describe a sequential held-out protocol:
- Each circuit was created only **after** the previous run had been scored and its "remediation rules" frozen.
- The Skill and knowledge pages "must not be revised before its own four-tier blind score is frozen", meaning four guidance tiers scored blind.

**No scores, tier definitions or run outputs are in the repository.**
- The `circuit-layout` Skill those runs evaluated is retired (`scripts/generate-agent-docs.test.mjs:131-133`).
- The fixtures now survive only as import-corpus compile tests (`packages/spice/src/corpus.test.ts:10-21`).
- No commit message in the 50-commit clone carries numbers.

**Quantitative drawing targets**, said to be "from human-drawn Gallery circuits" (`circuit-style-knowledge.md:38-81`). Grid units are 10 per pin step and a MOS symbol is 40 tall.
- **Pitches:**
  - stacked on one node: 60
  - side by side in a row: 60–80
  - differential-pair halves: 80–120
  - stage to stage: 100–140
  - port or label to its pin: 20–40
  - ground: 30 below its terminal
  - rail: 30–40 above the top row
  - rail overhang past the outermost tap: 20
- **Clearance:** at least 10 from unrelated objects, 20 beside rails.
- **Long wires:** a connection running more than about 250 across empty sheet becomes a pair of labels.
- **Self-check (`:73-79`):**
  - Utilization = n·3600 / ((bbox of part origins + 80) per axis). Target at least 0.36, aim ~0.45; below 0.40 reads loose.
  - Nearest neighbour ≤ 55.
  - Strip aspect ratio ≤ 3.5.
  - No code computes these; they appear only in generated copies of the doc.
- **Render-review checklist** (`:248-264`): at most **two** fix-and-re-render rounds; anything still unresolved is reported, not declared done.

**Dataset redraw programme.** `config/gallery-sources.json` lists the datasets redrawn with comparisons enabled: AnalogGenie (MIT), CircuitThink (Apache-2.0), AMS-Net (GPL-3.0), AnalogRetriever (MIT), Image2Net (Apache-2.0).
- Comparison verdicts: `match`, `notation` (written differently, e.g. an ideal source drawn as a port), `error` (dataset netlist wrong), `unclear` (figure ambiguous), `figure-only`. Accuracy excludes `figure-only`.
- Families: MOS, BJT, Op-amp, Inductor, Diode, Switch (`docs/specs/community-gallery.md:~480-535`).
- The numbers live only on the website's `/datasets` page; `reference-datasets/` is gitignored (commit `f8f7588`).

## (4) How imported SPICE is laid out without an agent

There is **no analog auto-placer**. `packages/spice/src/importer.ts:733-866` calls its "shelf" "deliberately a legible starting grid, not an analog auto-layout."

**Device grid:**
- Constants: grid 10, margin 80, pitch X 180, pitch Y 140, at most 8 columns.
- columns = min(8, max(1, ⌈√n⌉)); rows = ⌈n/columns⌉.
- Devices go in **source order**, row-major, rotation 0, no mirror.

**Cell Pin side** (`cellPinSide`, `:767-807`):
- The name decides first: a supply name (`/^(?:[ad]?vdd|vcc|vpwr|vpos|vplus|pwr)/i`) goes on top, a ground name (`/^(?:[ad]?vss|[ad]?gnd|vee|vgnd|vneg|ground)|^0$/i`) at the bottom, an output name (`/^(?:v?o(?:ut)?[pn+-]?|q|qb|qn|y|z)$|^v?out/i`) on the right.
- Otherwise connectivity decides: a net that only drives (MOS/JFET D, BJT C, OUT) with no sensing pin goes right; everything else goes left.
- Pins are rotated to face the block (top 90, bottom 270, left 0, right 180) and spaced 70 apart along their side.

**Wires:** none are drawn (`routes: []` at `:1375`). Connectivity lives as net membership plus a frozen `importReference` of terminal groups. Missing connections appear as transient guides from `deriveRoutingGuidance` (`packages/derived/src/routing-guidance.ts:76-140`):
- It runs **Kruskal's MST** over the visible connected components of each net.
- Each pair of components is linked by its closest endpoint pair (Euclidean distance, ties broken by priority, then key).
- Clicking a guide starts an ordinary wire.

**Other paths:**
- Instances left undrawn get the same shelf below the drawing (`packages/edit-engine/src/undrawn-instances.ts:25-75`).
- If the source carries RNL 0.4 records (`@PLACE`, `@ORIENT`, `@WIRE`, `$NET_LABEL`, …), that layout is used as written (`tools.md:334-365`).
- Everything else is the agent's job: "Place unplaced Instances or adjust the existing layout… wire missing connections in batches" (`tools.md:316-332`). `review_delivery` then reports `incompleteCells` and `unroutedConnections`.

## (5) Ideas to adopt in our harness (`claude -p` + MCP over Xschem)

1. **Batch runner, re-implemented in Python:**
   - One workspace directory per task (`ws/<id>/{design.sch, reference.sp, prompt.md, mcp.json, agent.log, verdict.json}`).
   - Run `claude -p --output-format json --mcp-config ws/<id>/mcp.json --strict-mcp-config --allowedTools "mcp__n2s,Read"` with the prompt on stdin.
   - Process-group timeout: SIGTERM, then SIGKILL 5 s later, and grade whatever was saved.
   - Parse `num_turns`, `usage` and `duration_ms` from the result JSON. On the subscription, `total_cost_usd` is notional; report tokens and turns instead.
   - Use the `--resume` / `.interrupted` semantics and a `--jobs N` worker pool.
   - Add a **scripted agent** that tests the pipeline with zero model calls.
2. **Reference self-grade gate:** grade each reference against itself before any run, and mark failures `ungradable` so they leave the denominator for a stated reason rather than silently.
3. **Upgrade our grader** (`src/n2s/graph.py`, currently networkx VF2 with `strict`/`nobulk`):
   - Collapse ground spellings into one node, but **only if the netlist does not use both 0 and VSS as distinct nets**; analog-canvas's regex would wrongly merge a VSS negative rail with 0.
   - Keep supplies as a fixed colour class.
   - Replace the always-`nobulk` mode with the **"auto" body rule** (ignore bodies only when one side leaves them unwritten or on their rail), and report `bodiesOnly`.
   - Report both `strict` and `lenient`.
   - Add **deviceTypeF1** and **connectionF1** as cheap deterministic partial credit next to GED.
   - Add a search budget and report `budgetExceeded`; never report a budget hit as a mismatch.
   - Require zero parse problems for `exact`.
4. **Two verifiers with separate roles:**
   - The name-based structural compare (topology kinds vs detail kinds, `parameters` on, recursion through hierarchy) is our **preservation gate**. It covers devices, models, parameters and hierarchy, and runs after every save → re-open → re-netlist (`xschem -n`).
   - Name-insensitive isomorphism is the benchmark metric and the dataset QA check.
   - Return actionable `fixes` (e.g. a pin-order action) inside the verify result.
5. **Second-agent redraw, with "agreed ⇒ datasetSuspect":**
   - Use it while building benchmark pairs from official Xschem/ALIGN drawings: an independent second redraw on any mismatch, with the two redraws graded against each other.
   - Adjudicate suspects by hand before they enter test.
   - Adopt the verdict taxonomy (match / notation / error / unclear / figure-only) for auditing the official-drawing ↔ netlist pairs.
6. **Transaction model for our Xschem MCP:**
   - A per-document `revision` and `expectedRevision` on every mutating tool.
   - All-or-nothing action lists with one undo entry, and `dryRun` that returns the diagnostic delta without bumping the revision.
   - Caller-chosen part ids, with a `placed` list in the receipt.
   - Receipt fields: `changedObjectIds`, resolved pin landings, `unwiredPins`, error and warning counts, stage names (`plan`, `apply`, `save`, `reopen`, `netlist`, `verify`).
   - Refusals that list **every** bad action (`actionIndex`, `dependsOn`).
   - `applied:false` / `NOTHING_CHANGED` for a no-op.
   - A recovery code per cause (`STALE_REVISION` → re-plan, never replay).
7. **Tool-surface ergonomics:**
   - Focused tools, each with a schema under about 5 KB.
   - `describe_tool` for lazy schema lookup.
   - Guidance served as MCP resources with section anchors.
   - `inspect pins` limited to 64 ids, so the agent never reads the whole design to wire.
8. **Engineer-like edit primitives:**
   - `mirrorOf` for differential halves and mirrors.
   - `pinAnchor` placement.
   - Wire refusals that return the obstacle and clear `via` points.
   - A `route-net` that draws a trunk with T-taps, never moves devices, and refuses as a whole with the obstacle named.
   - Distant-net labels on 1–2-grid stubs.
   - `arrange-labels` with `side:"outside"` so differential labels mirror.
9. **Definition of done = 3 gates:**
   - Topology equal.
   - Compactness: utilization ≥0.36, nearest neighbour ≤55, aspect ≤3.5, rescaled to Xschem units; also usable as a readability metric in the paper.
   - Render-review checklist, with at most two fix rounds; whatever remains is reported as unresolved.
10. **No-leakage protocol and baselines:**
    - Freeze rules and knowledge before each held-out set is created, and keep a README of "frozen evaluation facts" per test circuit.
    - Run a guidance-tier ablation (we must define our own tiers, since theirs are not published).
    - Report the exact rate with a Wilson 95 % CI, and keep errors and timeouts in the denominator (unlike their `summarize`).
    - Add the shelf + MST-guides import (source-order √n grid, pins by name or drive) as a trivial deterministic **no-layout baseline arm**.
    - Their three held-out netlists (112–144 MOS, 8–15 repeated Cells) are useful large hierarchical stress cases for our hierarchy reporting. Check their license before redistributing them.

---

# analog-canvas: the RNL text interchange and its connectivity model

`AC` = `/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/ext/analog-canvas` (AGPL-3.0, read only; only ideas, rules and numbers below, no code copied).

Last three commits, all dated 2026-11-17:
- `feaa227` (#2359): agent-written RNL now imports as written. Wires follow the path RNL draws, `$NET_LABEL`s become net labels, and a wire on the wrong net is left out on its own.
- `e27adf9` (#2360): a version-line record. Canvas reads and writes RNL 0.4, while the released rnl tools (core 0.5.5) and the RNL Skill still teach 0.3. A file in another language version now comes in as its circuit, undrawn, with `RNL_IMPORT_VERSION`.
- `ab2b0ea`: MCP 0.17.118 ships the "Draw a review in RNL" guide (`AC/docs/agent/mcp/tools.md:334-367`).

## 1. What RNL is

RNL ("rich netlist", upstream project rich-netlist/rnl) writes **how a circuit is drawn as statements inside the comments of its SPICE or Spectre netlist** (`AC/docs/specs/rnl-interchange.md:7-11`). The cards stay the electrical source and the `@RNL` blocks are a drawing layer.
- Canvas never writes RNL syntax itself. It sends edit-transaction operations to a WASM runtime (`@rich-netlist/runtime`) and reads back the runtime's snapshot (`:39-42`).
- Only language 0.4 is read (`:17-22`).

**Syntax elements.** Sources: the fixtures, `tools.md:334-367` and `packages/rnl/src/symbol-list.json`.

| Element | Meaning |
|---|---|
| `* @RNL(type="header") { @USE-PACKAGE(name="rnl-std-all", version="0.4"); @VERSION("0.4")}` | Header. Spectre uses `//` comments. `@DEVICE(model=…, type="nmos")` declares a model the files do not ship. |
| `#M1` | An instance |
| `&net` | A net |
| `%j` | A local point or usage |
| `$NMOS`, `$GROUND`, `$SUPPLY`, `$NET_LABEL`, `$JUNCTION`, `$IO_PORT` | Symbols or definitions |
| `=>` | Chains operations |
| `#M1:1` | Terminal *n* of the card, 1-based in SPICE order, so for M: 1=d, 2=g, 3=s, 4=b |
| `#M5:3::net` | The net of that terminal |
| `%g:p` | Pin `p` of a usage |
| `#M1 @PLACE(x, y) => @ORIENT("MY")` | Placement and orientation. Places are at the symbol's registration point. There are 8 orientations: `R0 R90 R180 R270 MX MY MXR90 MYR90`. Units are grid steps, y up, 1 step = 10 Canvas units (`tools.md:344-347`; `rnl-interchange.md:137-147`). |
| `&x @WIRE {#M3:1 %j #M1:1}` | A wire. **It declares its net.** Vertices can be terminals, named points, usage pins or coordinates `(x, y)`. `mode` is `auto` (default), `manhattan` or `straight`. Corners can be left to the mode. A bold wire is a power rail; a dashed wire to a MOS body is a body tie (`:264-276`). |
| `%j = (0,0); $JUNCTION @ATTACH %j => @PLACE(0,0)` | An explicit branch point (`:245-259`) |
| `%lm = $NET_LABEL @ATTACH &mid => @PLACE(4,0) => @ORIENT("R180")` | A net label. Unturned, its pin faces right and the name is on its left. |
| `%g = $GROUND @ATTACH #R2:2::net => @PLACE(…)` | Ground or supply glyphs. The glyph is attached to a net and its wire ends on `%g:p`. |
| `# @SELECT-INSTANCE(name="M*", recursive=true) => @SET-SYMBOL $NMOS` | Assigns a symbol to every matching instance at this level |
| `&vdd @ADD-TO $SUPPLY_NET_SET` | Marks a supply net |
| `@SET-SYMBOL(terminals=[[1,"d"],[2,"ck"],…])` | Binds drawn pins to call positions, by position (`:148-157`) |

**Symbol mapping table.** Example row: `$NMOS`, variant `textbook-3terminal`, registration offset `[1,0]`; pins d `[0,2]` dir 90, g `[-3,0]` dir 180, s `[0,-2]` dir 270; b is undrawn; box `[-3.4,-2.4,1.4,2.4]`. A test places every pin in all 16 orientations (`rnl-interchange.md:706-707`).

**Canvas-only meaning.** What only Canvas keeps is written with definitions that draw nothing: `$CANVAS_NAME`, `$CANVAS_UNNAMED`, `$CANVAS_VARIANT`, `$CANVAS_TYPESETTING` (on `#`), `$CANVAS_LABEL`, `$CANVAS_PARAMETER_TEXT` (`:291-322`).

**Real example** (`AC/netlists/rnl-agent-drawing/net-labels.sp`, complete):
```
R1 in mid 1k
R2 mid 0 1k
* @RNL(type="header") { @USE-PACKAGE(name="rnl-std-all", version="0.4"); @VERSION("0.4")}
* @RNL {
*   #R1 @PLACE(0, 4); #R2 @PLACE(0, -4);
*   %j = (0, 0);
*   &mid @WIRE {#R1:2 %j #R2:1};
*   $JUNCTION @ATTACH %j => @PLACE(0, 0);
*   %lm = $NET_LABEL @ATTACH &mid => @PLACE(4, 0) => @ORIENT("R180");
*   &mid @WIRE {%j %lm:p};
*   %li = $NET_LABEL @ATTACH &in => @PLACE(0, 9);
*   &in @WIRE {#R1:1 %li:p};
*   %g = $GROUND @ATTACH #R2:2::net => @PLACE(0, -9); #R2:2::net @WIRE {#R2:2 %g:p}
* }
```
It imports as 5 routes and the net labels `in` and `mid` (`rnl-agent-import.test.ts:72-88`). `ota5t-auto-wires.sp:13-39` is a 5-transistor OTA with 18 wires written pin to pin in `auto` mode.

## 2. How an agent-written drawing is validated, and what is rejected

**Agent loop** (`tools.md:334-367`):
1. Write the records into the source netlist.
2. Import with `open-local`.
3. Read `source.diagnostics`, which are given at `file:line:col`.
4. Fix those lines, re-import, then run the review checks.

**Import pipeline** (`planRnlImport`, `apps/editor/src/features/netlist-export/rnl-import.ts`):
1. **Version gate.** A file whose language is not 0.4 comes in as its circuit, undrawn, with `RNL_IMPORT_VERSION` naming `rnl upgrade` (`rnl-interchange.md:378-384`).
2. **Electrical import first.** The unchanged SPICE/SCS importer builds the circuit. The intermediate representation (CircuitIR) never carries geometry: "a cell with a `placement` property is rejected" (`circuit-ir.md:25-26`). Source identity never joins nets (`:35-37`).
3. **Runtime snapshot.** The RNL runtime reads the same files. Its findings are reported at file:line (`RNL top.sp:23:5 RNL4204 wire-net-mismatch: …`) as `RNL_IMPORT_RNL_ERROR` or `RNL_IMPORT_RNL_FINDING`. Only domains RNL0–RNL6 are reported; tool and implementation notes RNL7–9 are suppressed (`:651-655`).
4. **Drawing overlay** (`packages/rnl/src/import-routes.ts`):
   - Each wire is split into **runs**. A run ends at each pin or point, except where the wire runs straight through it and no other wire reaches it (`:248-275`; "straight through" = cross product < 1e-9 and dot > 0).
   - **Wrong net.** If either end of a run lies on a pin or junction whose netlist net differs from the wire's declared `&net`, that run goes into `strays` and is dropped. The rest is still drawn: `RNL_IMPORT_WIRE_WRONG_NET`, naming at most 8 statements `@file:line:col` (`:296-301`, `:425-428`).
   - Wires that join several nets (buses), or whose ends cannot be named, are skipped: `RNL_IMPORT_WIRE_SKIPPED`.
   - Zero-length runs are left to touching.
   - A path the import cannot follow through its vertices is drawn straight: `RNL_IMPORT_WIRE_PATH`.
   - **Overlap.** Two mode-drawn wires of the same net that run along each other are reported, because RNL joins wires only at shared pins or points, so their branch would show no dot: `RNL_IMPORT_WIRES_OVERLAP`, with the hint "give the branch a point with `$JUNCTION`". The test is: same net, different wires, at least one mode-drawn, collinear within `NEAR`=1e-3 Canvas units, shared length > `NEAR` (`:630-681`).
   - **Grid.** Parts snap to `PART_GRID`=10 and corners/junctions to `CORNER_GRID`=2 Canvas units. Off-grid places get `RNL_IMPORT_SNAPPED` (`rnl-snapshot.ts:135-153`; spec `:646-650`).
   - Parts RNL does not place keep the importer's placement (`RNL_IMPORT_UNPLACED`).
5. **Netlist-authority gate.**
   - `drawnProject` (`rnl-import.ts:131-165`) requires `sameCircuits(imported, drawn)`. That is `sameElectricalCircuit` on `projectElectricalGraph`, for the top and for each uncalled Cell (`:257-276`).
   - Otherwise it requires `writesFileNetlist`: re-export, re-import, and compare with the file's own netlist (`:180-222`).
   - If neither holds: `RNL_IMPORT_CHANGES_NETLIST`. If `serializeProject` throws: `RNL_IMPORT_INVALID_DRAWING`.
   - In both cases the drawing is **discarded** and the circuit comes in undrawn. "Equal" must be the comparison's "equal", never "unknown", and parameters are compared as text (`spec :656-669`).
   - The result is `drawing: "preserved" | "partial" | "discarded"`.

**Fixture outcomes:**
- **`ota5t-auto-wires.sp`:** 18 routes and 8 bends; every leg is level or upright; no `WIRE_PATH`. `RNL_IMPORT_WIRES_OVERLAP` reports "4 wires" at lines 25–28 (M4 drain to M2 and to CL; M1 and M2 sources to M5) (`test :42-70`).
- **`wrong-net-wire.sp`:** line 23 `&x @WIRE {#M3:2 #M2:1}`, where M2:1 is on `out`. Result: drawing `partial`, the RNL4204 finding at 23:5 plus `WIRE_WRONG_NET`, no `INVALID_DRAWING`, all parts placed, 17 routes (`:90-110`).
- **`rnl-invalid-drawing/reset-chain.scs`:** `rst` is bound to positional terminal 3, which is D1/D2, not RESET. The single wire `&RESET @WIRE(mode="straight") {#X1:3 #X2:3}` is dropped. Routes = `[]`, the drawing is still `partial` (parts placed), and the netlist still prints `subckt dut (VDD VSS D1 CLK RESET Q1 QB1 D2 Q2 QB2)` (`rnl-import-safety.test.ts:19-68`).

**Before this change** (commit `feaa227`), one wrong-net wire made the Project unsaveable, so the **whole** drawing was discarded. "Left out" now means only the offending run, and a fully partial acceptance gets per-statement blame.

**Round-trip grading** (`rnl-benchmark.test.ts:576-678`):
- L0: export blocked or import failed.
- L1: imports and serializes.
- L2: electrical graph "equal" and netlist identical.
- L3: L2 plus no drawing differences and no rendered differences.

Reported on 200 circuits: SPICE 198/197/157, Spectre 196/192/154. These look like counts reaching ≥L1/≥L2/L3; I infer that from the harness, the commit does not say it.

## 3. Connectivity rules

**RNL file semantics.**
- "RNL never connects by position" (`rnl-interchange.md:255-256`). Connectivity is by reference only: the net each wire declares, plus named points.
- "Coordinate coincidence does not name a shared junction" (`import-routes.ts:82-83`). A bare `(x, y)` endpoint becomes its own anonymous anchor.
- The export makes every contact explicit: dots become `$JUNCTION` usages with an `@PLACE` each, and a wire through a junction lists it only where it joins (`:254-259`, `:265-268`).

**Canvas editor model** (`connectivity-and-routing.md`):
- **Crossings never connect** (`:16`). The optional `crossingStyle:"hop"` is presentation only (`authoring.md:29-33`).
- **Contacts.** Exact visible endpoint coincidence is a contact. Newly reached endpoints merge Base Nets; incompatible domains or names are rejected (`:141-145`). A tap or new junction on a route splits it, and dots derive from branches (`:154-155`).
- **Dot rule.** Three distinct visible directions, or three coincident terminals, require a dot. Bends are not contacts (`:348-350`).
- **Overlap.** Collinear overlap of the same net is unioned and never persisted. Unowned degree-2 junctions are removed (`:17-21`).
- **Nets.** Base Nets are physical, built from routes and contacts. Logical Nets join Base Nets by case-folded authoritative names in one scope, or by matching formal Pin names. "Spelling never merges geometry". `net-name-hint` and `spice-source` never join (`:311-319`). A net label on a formal Pin must match its name (`:320-323`). A named global net bridges by itself; local names need route, contact or label evidence (`:249-250`).
- **ERC and visual findings** (`:282-292`):
  - `ERC_TOUCHING_NOT_CONNECTED`: a pin on another net's route.
  - `ERC_OVERLAPPING_NETS` (error): different nets running collinear over a common span.
  - `ERC_DANGLING_WIRE`: exempt if a same-net label is within 4 grid steps.
  - `ERC_NET_LABEL_NAMES_NOTHING`, `ERC_NET_JOINED_ONLY_IN_DATA`, `ERC_SHORTED_DEVICE`.
  - Visual codes: `VISUAL_AMBIGUOUS_JUNCTION`, `VISUAL_WIRE_THROUGH_SYMBOL`, `VISUAL_TERMINAL_ON_FOREIGN_ROUTE`, `VISUAL_ROUTE_OVERLAP`, `VISUAL_LABEL_CLEARANCE`, `VISUAL_LABEL_RUN_ON`, `VISUAL_TERMINAL_DEPARTURE`.
  - An agent transaction that leaves a junction on another net's route is refused (`:363-364`).

**Label binding.**
- A Net Label is a name claim plus bound text. Free text names nothing (`authoring.md:512-521`).
- A label moved within 20 units of its own wire stays attached; further away it is free but still names its net (`:558-560`).
- A free label within one grid square of its net's nearest junction moves with that junction (`connectivity :157-159`).
- On import, a label attached to its net snaps to a Cell Pin within 4 grid steps (a power label to a junction within 4), otherwise to a wire of its net within 3 (`rnl-interchange.md:593-600`).
- **Two facts** (`names-and-labels.md:14-36`): the electrical name is what netlists and agents read; the label display is presentation only. A display must spell the name (one `_` may be omitted at a subscript start). A display alias, e.g. `X1` drawn as A1, has no identity.
- Standard looks table (`:49-56`): V_DD, M₁, V_in+, I_out and so on, with an italic lead letter and upright subscript.

**Route graph** (`docs/agent/routegraph.md`):
- Node roles: `endpoint`, `bend` (degree 2, no dot), `tap`/`junction` (a real branch), `label-anchor`.
- Edges: `escape`, `trunk`, `link`, `label`. Positions are snapped to a 10-unit grid.
- Any conflict returns no edits: no partial commit.

## 4. A good analogous text drawing format for our pipeline

Proposal: an **N2S drawing layer (DL)**. It is one text source of truth, compiled to xschem `.sch` and draw.io. It lives either as `* @N2S` comment blocks inside the SPICE netlist, or as a sidecar file keyed to the netlist.

**Design rules taken from RNL:**
1. **Netlist authority.** The DL can never add or remove a connection.
2. **Wires declare their net and reference endpoints** (`M1.D`, a point `j1`, a label or glyph pin). Coordinates are only corners.
3. **Branch points are explicit** (`point j1 (x,y)`), so dots are intended, not accidental.
4. **Partial acceptance.** A run whose endpoint's netlist net differs from its declared net is dropped. Each finding carries its line and column.
5. **Integer grid, y up, 8 orientations.** Map these to xschem `rot`/`flip` with a table tested in all orientations, as AC does in 16. Do not hand-derive the mapping.

Sketch (my syntax, not RNL):
```
* @N2S v=1 grid=10
* place M1 (-6,0) R0 ; place M2 (6,0) MY ; place M3 (-6,8) MY ; place M4 (6,8) R0
* sym M3 M4 axis=x0 role=mirror ; sym M1 M2 axis=x0 role=diffpair ; flow inp->out L2R
* point j1 (-6,4)
* wire x : M3.D j1 M1.D
* wire x : j1 (-3,4) M3.G
* label out (12,4) face=W ; wire out : M4.D (6,4) @out
* gnd g5 (0,-10) ; wire 0 : M5.S g5
```

**Validator, run on every edit** (save, re-open, re-netlist, verify):
1. Parse and resolve references. Unknown device, pin or point is reported at line:col.
2. **Reference check (RNL-style).** Split each wire into runs; compare each run's declared net with the netlist net of its endpoints; drop and report wrong-net runs.
3. Compile to `.sch` (`C {sym} x y rot flip {…}`, `N x1 y1 x2 y2 {lab=…}`, `lab_pin` for labels).
4. **Geometric check.** Re-netlist with xschem headless and compare the graph with the source netlist, giving `equal` / `partial` / `discarded` like AC. Xschem connects by position, which our `src/n2s/extract.py:1-8` (git HEAD) also assumes: T-junction endpoints connect with TOL=1.5, crossings do not. So this step catches what the reference check cannot: accidental touches, unintended T-junctions, and same-net overlaps that hide a branch.
5. **Visual and convention findings**, mapped back to DL line numbers: crossings, wire through symbol, label clearance, dangling end, and convention violations such as symmetry, supply up and flow direction.

The LLM edits the DL as text diffs (whole drawing or small patches). The diagnostics carry line numbers, so the repair loop can blame exact statements, as AC's guide does.

**Decompiler (`.sch` → DL).** Official human xschem drawings decompile to the same DL. That gives one representation for dev exemplars, few-shot prompts, and the comparison between generated and official drawings.

## 5. Research novelty vs. reuse

**Reuse** (cite as prior art; ideas only, because AC is AGPL; I did not check the RNL project's own license):
- Drawing stored in netlist comments.
- Wires bound by reference with declared nets and explicit `$JUNCTION`s.
- The netlist-equality gate with preserved/partial/discarded outcomes.
- Wrong-run drop with file:line blame.
- The overlap-hides-branch warning.
- The 8 orientation codes and a symbol table with registration offset.
- The ERC and visual code set.
- The L0–L3 round-trip grading.
- The label census (count, text, anchor, alignment, turn, size, ink: `rnl-interchange.md:767-776`).
- The standard label looks and the name/display split.

**Candidate novelty** (absent in AC, which is a hand-coded editor):
1. **Learned, checkable conventions.** AC places mirror images with no symmetry constraint ("No mirror copies connectivity or adds a symmetry constraint", `authoring.md:101-102`), and its styling is hand-ruled (`arrange-labels`, the `textbook` preset). We would learn symmetry axes, mirror and differential pairs, bias-branch side, supply up / ground down, signal flow and feedback placement from dev official drawings, write them as DL constraints, and verify them.
2. **Dual-semantics verification.** The declared-reference check plus position-based re-netlisting, i.e. "perceived connectivity == netlist". This is the inverse of Masala-CHAI and goes beyond RNL, which never connects by position.
3. **The LLM decides which nets become labels.** RNL gives `$NET_LABEL` but no policy. Our ANCHOR idea, measured against official drawings.
4. **Official-drawing similarity metrics in DL space:** relative placement order, orientation agreement up to symmetry, label-vs-wire decision F1, junction and crossing counts, plus a label census against human ground truth. AC's L3 measures self round-trip, not agreement with a human drawing.
5. **Ablation of the diagnostic granularity** (line-level partial acceptance vs. whole-drawing rejection) as a factor in the repair loop.

**Open items, not verified:**
- The rich-netlist/rnl-benchmark corpus (200 circuits) might serve as an external dataset; its contents and license were not inspected.
- Interoperating with RNL 0.4 is possible, but the ecosystem's version split (0.4 vs 0.3) is unresolved upstream (rnl#620).

---

# virtuoso-bridge-lite (MIT): how it generates and verifies schematics, and what we can reuse

Clone root: `/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/ext/virtuoso-bridge-lite`. Paths below are relative to `src/virtuoso_bridge/virtuoso/schematic/` unless they say otherwise. The license is MIT (`LICENSE`: "Copyright (c) 2025-2026 Zhishuai Zhang, Xintian Li, Nan Sun, Lu Jie"). If we adapt any code, that notice and the permission text must go into THIRD_PARTY.md and into the header of each adapted file.

The repo has two separate generation paths:
- **SchematicPlanner** (`planner.py`) applies a few fixed rules on a grid.
- **Manifest import** (`exact_geometry.py` + `manifest.py`) keeps an existing drawing's coordinates exactly.

Neither path infers topology or design intent. ADR `docs/adr/0002-deterministic-schematic-planner.md:93-99` says it will not infer differential pairs or output stages from names.

## (1) SchematicPlanner

**Inputs** (`planner.py:80-330`):
- `SchematicInstanceSpec(name, lib, cell, terminals{term:net}, view="symbol", kind, orientation, output_stage=False)`, lines 80-121.
  - `kind` is inferred from the cell name when not given: `pmos`/`pch` gives PMOS, `nmos`/`nch` gives NMOS, anything else is OTHER (`infer_device_kind`, 69-77).
  - MOS terminal names are upper-cased to D/G/S/B.
- `SchematicPinSpec(name, direction="inputOutput", row, orientation="R0")`, lines 124-140.
- `GridPositionConstraint(instance, col?, row?, strength=HARD)`, lines 143-164. At least one of col/row is required.
- `DifferentialPairConstraint(left, right, row?, center_col=1.5, separation=1.0, strength=HARD)`, lines 167-190.
- `SchematicPlannerConfig` defaults (193-220): `grid_spacing=1.5`, `nmos_row=0`, `other_row=1`, `pmos_row=2`, `pin_column=-1`, `output_column=5`, `output_column_step=1`.
- `SchematicPlanRequest.from_readback(...)` (261-330) turns a read-back schematic into a request:
  - each instance gets HARD `col = x/spacing`, `row = y/spacing`;
  - the read orientation becomes an explicit (HARD) orientation;
  - pins get rows 0, 1, 2, … in name order, because the reader returns no pin coordinates;
  - `output_instances` marks output-stage instances.

**How constraints are resolved** (`assign`, 634-687). Each value is stored per instance and axis (`col`, `row`, `orientation`) as an `_Assignment(value, strength, priority, rule)`:
- **Same value:** the entry is upgraded if the new one is HARD and the old one SOFT, or if both have equal strength and the new priority is higher.
- **Different value, both HARD:** `CONFLICT hard_constraint_conflict`.
- **Otherwise:** the new value wins if it is HARD, or if both are SOFT and the new priority is higher. The loser is recorded as `RELAXED soft_constraint_relaxed` with the message "relaxed <rule>=<v>; using <rule>=<v>".
- A diagnostic is `ConstraintDiagnostic(level, code, message, subjects)` (223-230).
- **Pre-checks** (565-628) for `duplicate_instance`, `duplicate_pin`, `unknown_instance` and `unknown_pair_instance` raise `SchematicPlanningError` before any rule runs.

**Placement algorithm, step by step** (`plan`, 564-848; every loop runs in sorted name order, so the result does not depend on input order):
1. **Seeding** (689-730), in sorted-name order:
   - row = polarity row (SOFT, priority 10, rule `polarity-row`);
   - output-stage devices get col = 5 + k·1 (SOFT, 30, `output-stage-column`);
   - other devices that are not pair members and have no column constraint get col = 0, 1, 2, … (SOFT, 10, `deterministic-grid-order`);
   - an explicit orientation is HARD, priority 100.
2. **Explicit positions** (732-753) at priority 100, with the constraint's own strength.
3. **Differential pairs** (755-790) at priority 50, with the pair's strength:
   - left col = center − sep/2, right col = center + sep/2;
   - if the pair has no row, it uses a member's HARD row if one exists, else the left member's row;
   - orientation is left `R0`, right `MY`.
4. **Defaults** (792-810): orientation `R0` (SOFT, 0) and a fallback column.
   - Every right pair member therefore emits one extra RELAXED diagnostic (default `R0` loses to `MY`). Expect this as noise.
5. **`_resolve_collisions`** (850-927): a loop over grid cells.
   - It finds the first cell, in sorted order, that holds more than one instance.
   - `movable` = the instances in that cell with at least one SOFT axis. If none, the result is `CONFLICT hard_grid_collision`.
   - The mover is the movable instance with the fewest HARD axes; ties go to the last name in sorted order.
   - If its col is SOFT it moves col+1 until the cell is free; otherwise row+1.
   - The move is logged as `RELAXED soft_grid_collision_resolved`.
   - "Collision" means exact equality of (col, row) points, not bounding-box overlap. Col 1.0 and col 1.5 on the same row are not flagged even though the symbols overlap.
6. **`_check_pair_results`** (929-968): checks the exact symmetric columns, equal rows and R0/MY. Failure is `hard_differential_pair_conflict` (CONFLICT) or `soft_differential_pair_relaxed`.
7. If any CONFLICT exists, raise with all diagnostics. Otherwise x = col·1.5 and y = row·1.5; pins go at (−1·1.5, row·1.5).
   - Pins are never checked for collisions, either with each other or with devices.

**Applying the plan** (`apply`, 408-451): connectivity is drawn with labels only, no wires.
- Each instance is created, and each MOS gets `add_net_label_to_transistor` on D/G/S/B.
- The stub direction is MOS-aware (`ops.py:274-296`): G goes left; D goes up for NMOS and down for PMOS; S goes the opposite way; B goes right. These are transformed by the instance orientation.
- Any other terminal gets a stub plus label along the dominant axis from the symbol center (`ops.py:298-309`). Stub length is 0.25 (preset "default") or 0.5 with `lowerCenter` justification (preset "clean", `ops.py:311-320`).
- Pins are created with `schCreatePin`. The editor's exit path runs `schCheck` and `dbSave` (`editor.py:103-111`).

**`verify_readback`** (453-541) compares the plan against `read(..., include_positions=True)` and emits these mismatch codes: `missing_instance`, `lib_mismatch`, `cell_mismatch`, `position_mismatch` (abs tolerance 1e-6), `orientation_mismatch`, `terminal_net_mismatch` (one per terminal, by net name), `unexpected_instance`, `missing_pin`, `pin_direction_mismatch`, `unexpected_pin`. `require_valid()` raises if there are any.

The written conventions in `skills/virtuoso/references/schematic-recreation.md:75-83` are the same as the code: grid 1.5, NMOS at the bottom and PMOS at the top, current sources then signal path then loads within a stage, pin column at the left, output stage at columns 5-6, no wires.

## (2) Exact-geometry solver and manifest import

**Variables** (`exact_geometry.py:181-226`):
- `instance:<ref>` (symbol origin), `port:<occurrenceId>`, `junction:<id>`, `bend:<route>:<i>`, `annotation-start:<id>`.
- Each variable has a preferred point, the scaled source coordinate: X = ox + (x − minX)·s and Y = oy + (maxY − y)·s (the y axis is flipped; 174-179).
- An endpoint is an expression `(variable, offset)`. For an instance terminal, the offset is `orient_offset(pinOffsets[pin], orient)` (table at 84-101); for anything else it is (0, 0).
- Source (rotation, mirror) maps to a Cadence orientation through an explicit table of 16 entries (24-41). Because y is flipped, rotation 90 maps to `R270`.
- An endpoint that is ambiguous across expanded instances is an error (228-255).

**Equalities** (`add_exact_edge`, 263-294):
- An edge is each pair of consecutive route points (296-321), each contact's endpoint 0 paired with endpoint i (323-340), and each annotation stub (342-365).
- If the two source points share x (|Δ| ≤ 1e-12), add an X equation; if they share y, add a Y equation. Each equation means varA + offA = varB + offB on that axis.
- Diagonal edges keep their expected Δ (scaled source delta) for the audit.

**`solve_axis`** (367-406), run separately for each axis:
1. Build a weighted graph with edge weight δ = offA − offB.
2. Run BFS from each unvisited root in sorted order to get relative offsets r_v.
3. If a cycle closes inconsistently (difference > 1e-9), raise ValueError naming the edge.
4. Each connected component C gets one free translation t_C = (1/|C|)·Σ_{v∈C}(p_v − r_v). This is the least-squares fit to the preferred points: it minimizes Σ(t + r_v − p_v)².
5. Each variable's value is t_C + r_v, rounded to 9 decimal places.

The solver has only equalities: no ordering, no non-overlap and no spacing inequalities. When the pin offsets change, origins move so that every horizontal or vertical relation of the source stays exact.

**Geometry audit** (417-446, summary at 569-584):
- Re-evaluate every edge with the solved values.
- Violation `X` or `Y`: an axis-equal edge is no longer equal.
- Violation `DX` or `DY`: on a diagonal edge, the actual Δ along that axis is 0 or has the opposite sign of the expected Δ (collapse or inversion).
- Any violation raises "retains N exact coordinate violations".
- `geometryAudit` reports `sourceEdges`, `horizontalEdges`, `verticalEdges`, `diagonalEdges`, `xEquations`, `yEquations`, `xComponents`, `yComponents`, `afterViolationCount=0`.
- Derived geometry (468-548):
  - bulk label stubs are 4 grid units outward along the dominant axis from the origin, with the label oriented inward;
  - bulk-to-source shorts;
  - `expandedLinks`, which tie together expanded instances that share a source pin and a net.

**Dogleg insertion** (`manifest.py:929-1029`, `apply_terminal_escape_detours`, clearance 6 grid units):
1. For every route segment, find the obstacles: terminal anchors of other nets that lie strictly inside the open, collinear, axis-aligned segment (`_point_on_open_axis_segment`, 839-848; exact float equality).
2. The segment must end on a terminal of its own net. If not, or if the segment is diagonal, raise ValueError.
3. Choose that terminal (the first by (ref, pin)). The offset sign is −1 if the terminal lies on the negative side of its instance origin on the axis perpendicular to the segment, else +1. Offset = sign·clearance.
4. Insert [start + offset, end + offset, end], a three-segment bracket.
5. If the terminal is the segment's end and the start point is used only once on that net, the start point itself is moved instead, giving an L.
   - Caveat (my reading): this can pull a route start away from a port occurrence. Readback would catch it.
6. Each change is logged as {routeId, edgeIndex, terminal, foreignPins, clearance}.

It does not check wire-wire crossings or wires crossing symbol bodies.

**Snapping to the database grid** (1036-1086): units = grid·dbu.
- Snapping uses floor(v·units + 0.5)/units (round half-up, chosen because it commutes with integral pin offsets).
- It raises if a master pin offset is not integral in DBU, or if a non-degenerate segment collapses.
- It records `shiftedPointOccurrences` and `maxShiftInUserUnits`.

**Display-only power rails** (851-926): a straight rail tail with one free `route-anchor` end is drawn on `annotate/drawing` with no net, and only if:
- it touches nothing else except at the join;
- no pin or port lies on it;
- it is supported by a real path on the same net.

**Import transaction** (`import_manifest_circuit`, 1334-1628):
1. Plan, add doglegs, refuse an existing target unless overwrite is set, snap.
2. In a staging cell `__vb_stage_<uuid16>`:
   - `dbCreateNet` for every net;
   - for each instance: create it, set CDF parameters (callbacks run inside errset, cell defaults restored; 777-836), and bind every terminal explicitly with `dbCreateInstTerm` (710-721);
   - draw every wire segment as a separate `schCreateWire` added to its named net (741-755, 1114-1136). Multi-bend wires are split because some IC6.1.8 builds keep only the first leg.
3. `check_and_save` must pass, then `verify_manifest_circuit` must pass.
4. A second `check_and_save` and a second verification must give an identical dict. This catches `schCheck` re-deriving connectivity from geometry and splitting or merging nets.
5. Install with `dbCopyCellView` after backing up to `__vb_bak_*`; rollback runs inside SKILL (1202-1287).
6. Final check plus verification of the installed cell, which must equal the staged result.
7. On any failure, roll back (1290-1324) and clean up.

**Process-map pin audit** (`validate_process_master_offsets`, 576-650): reads the bbox centers of the live symbol pins, divides by `gridUnit`, rounds to 9 decimals, and requires exact equality with the map's `pinOffsets` before any edit.

## (3) Diagnostics

`diagnostics.py` adds no geometric checks of its own. Problem detection is whatever `schCheck` reports (its counts are authoritative); the module captures that information precisely:
- **Log slicing** (`schematic_check_save_diagnostics_skill`, 94-157): `hiFlushLogFile`, record the CDS.log length, run `schCheck(cv)` to get (errors, warnings), flush, read only the bytes appended; then the same around `dbSave`. Returns `("vbCheckSave" err warn saved logAvail checkLines saveLines)`.
- **Line classification** (37-45, 350-387):
  - stream tag `^\\([A-Za-z])`: `\e` is error, `\w` is warning;
  - severity `^\s*(?:\*+\s*)?(ERROR|WARNING|WARN|INFO)(?:\s*\*+)?\b`;
  - code `\b([A-Z][A-Z0-9]*-\d+)\b`;
  - lines with none of the three are dropped.
- **Synthesized diagnostics** (229-275): a placeholder when the counts are > 0 but no message lines were found; an error when `dbSave` returns nil; a warning when log capture is unavailable.
- **Status values** (277-282, 390-481): `saved`, `check_failed`, `save_failed`; on transport failure `timeout`, `blocked` (modal dialogs found through read-only X11 window discovery, 484-508, never dismissed), `operation_error`, `protocol_error`. An optional CIW screenshot is taken on errors, but skipped when the channel is blocked.
- **Other detectors:**
  - `classify_netlist_import_log` (`netlist.py:629-641`): keyword classes for missing master/devmap, missing include, pin mismatch, syntax error;
  - the reader flags `nlAction=ignore`, i.e. instances excluded from netlisting (`reader.py:74-80`);
  - the reader validates that the payload frame is complete (sections in order, minimum field count per record) and raises rather than returning a partial schematic (`reader.py:281-314`).

## (4) Netlist and schematic round trip

**Export** (`netlist.py:128-255`):
- Uses the OCEAN calls `simulator('spectre)`, then `design(lib cell view "r")`, then `createNetlist(?recreateAll t ?display nil)`, with `asimenv.startup projectDir` redirected to a private 0700 `/tmp` directory and restored inside `unwindProtect`.
- Downloads the whole netlist directory (to keep includes), requires `input.scs` to be present, and swaps it in atomically with a backup (109-125, 258-324).

**Import** (`442-567`):
- `spiceIn` runs from the shell, not SKILL `system()`, which deadlocks the CIW.
- Parameter file (977-1010): `language`, `netlistFile`, `importSubList=cell`, `outputLib`, `refLibList`, `outputViewName/Type="netlist"`, `simName`, `outputSimName`, `overwriteCells all|none`, `devMapFile`, `masterCellForGnd "gnd"`, `logFile`.
- Default devmap: resistor→res, capacitor→cap, inductor→ind (435-439).
- Then `conn2Sch` writes to a temporary view, which `dbCopyCellView` copies onto the target, after refusing a target that is open for editing (327-430).
- One subcircuit per call; hierarchies are imported leaf-first.

**Connectivity for verification** (no geometric extractor; OA keeps instTerm→net):
- `read_schematic` (`reader.py:62-118, 347-482`): instances with xy/orient/bBox, `TERM|term|net`, CDF parameters, nets with `inst.term` lists, pins with direction, net and occurrence count (`length(term~>pins)`).
- **`verify_manifest_circuit`** (`manifest.py:1706-1856`):
  - instance count, master, xy (abs 1e-9), orientation;
  - CDF values compared with engineering-suffix parsing (f, p, n, u, m, k, meg, g, t; rel 1e-9; 1631-1661);
  - every expected terminal connected;
  - **partition bijection:** for each source net, the actual nets its terminals landed on must be exactly one (otherwise "split", reported with the terminal list); for each actual net, the source nets mapped to it must be exactly one (otherwise "merged");
  - pins: present, inout, correct port net, repeated-occurrence count.
- `netlist.md:445-464` documents the Spectre↔CDL text mapping (subckt/ends, `\<0\>` buses, capacitor→cap, `C=`) and CDF→netlist parameter renames (`acm→mag`, `vdc→dc`; `vsin` is netlisted as `vsource type=sine`).

## (5) What to adapt into our pipeline (CP-SAT placer, junction-aware router, xschem/draw.io output)

Ranked by value for our goals. Effort assumes Python only, with no SKILL or Cadence dependency.

1. **Partition-bijection connectivity verifier** (`manifest.py:1730-1806` plus parameter compare 1631-1661).
   - Today `src/n2s/graph.py:61,180` and `pipeline.py:39` answer only "isomorphic or not".
   - Because instance names are preserved in our pipeline, this check gives localized diagnostics: which source net split, at which terminals; which nets merged; which parameter changed. That is exactly what the LLM fix loop and per-change verification need.
   - Run it on the xschem re-netlist and on `extract.py` output.
   - Effort: 0.5 day plus tests.
2. **Stage, check twice, install transaction** (1334-1628), mapped to files:
   - write to a temporary .sch; netlist it, reopen and re-save it, netlist it again;
   - require identical verifier output on both passes and a pass on the source netlist;
   - then `os.replace` into place, keeping a backup.
   - This is the user's "save, re-open, re-netlist, verify after every change". Effort: 0.5 day.
3. **Axis-equality solver** (`exact_geometry.py:263-294, 367-406, 417-446`): adapt as a standalone module of about 150 lines.
   - Use A: convert official human drawings (the ALIGN or xschem references) into our symbol library, whose pin offsets differ, while keeping every horizontal and vertical relation exact. This gives fair reference-agreement targets and exemplar templates for the reproduce-the-official-drawing objective.
   - Use B: a post-route straightening and audit pass. Turn the edges that should be straight (gate buses, drain-to-load) into equalities; an inconsistent cycle means the constraints cannot all hold, and diagonal Δ sign checks catch collapses.
   - Ordering and non-overlap inequalities stay in CP-SAT (the solver has none); we could also feed these equalities into CP-SAT directly.
   - Effort: 1-1.5 days.
4. **Foreign-terminal-on-segment audit and deterministic dogleg** (`manifest.py:839-848, 929-1029`).
   - Add as a hard check in our checker and as a cheap repair for router or LLM edits that run a wire over another net's pin, which is a short or an ambiguity in xschem.
   - Extend it to symbol bodies, which the original does not check.
   - Effort: 0.5 day.
5. **Hard/soft provenance diagnostics** (`planner.py:223-243, 634-687, 850-968`): adopt the data model (level, code, rule, subjects), not the greedy algorithm.
   - Each house rule (differential pair R0/MY, polarity rows, pin column, output column) becomes a reified soft literal in CP-SAT; after solving, emit RELAXED for every violated one.
   - When the hard constraints are infeasible, use assumption literals and `SufficientAssumptionsForInfeasibility` to name the conflicting rules.
   - This feeds the LLM loop, the ablations and the paper's conflict reporting. Effort: 1 day.
6. **Plan-adherence readback** (`planner.py:453-541` mismatch codes): after LLM editor operations, re-read the xschem file and diff it against the intended plan (position, orientation, terminal net, unexpected objects). Effort: 0.25 day.
7. **Symbol pin-offset audit and grid snap guard** (`manifest.py:576-650, 1036-1086`): parse the xschem `.sym` pin boxes and compare them exactly with `symbols.py`; check that pin offsets are integral on the snap grid and that snapping collapses no segment. Effort: 0.25-0.5 day.
8. **Smaller pieces:**
   - orientation and mirror table plus `orient_offset` (`exact_geometry.py:24-101`), to unit-test xschem rot/flip mapping;
   - check-log severity and code regexes (`diagnostics.py:37-45, 350-387`) for classifying xschem netlister stderr;
   - Spectre↔CDL rules (`netlist.md:445-464`) to widen the parser for the multi-dataset benchmark;
   - `from_readback` idea (`planner.py:261-330`): an official drawing becomes HARD grid hints, giving an oracle-placement upper-bound arm.
   - Total about 1 day.

**Not worth adopting:**
- **The planner's placement algorithm**: point-only collision test and a +1 column shift, weaker than CP-SAT. Its fixed rules can still be cited as an external convention set to cross-check our learned conventions.
- **All SKILL, spiceIn/conn2Sch and OCEAN code**: needs Cadence. Note that spiceIn plus conn2Sch is a commercial auto-schematic flow a reviewer may ask about; we cannot run it.
- **Label-only drawing**: it contradicts our goal of reproducing official drawings, though it could serve as a trivial baseline.

**Total effort** for items 1-7: about 4-5 engineer-days.
---

# virtuoso-bridge-lite (MIT) agent architecture: what n2s can adopt

Clone: `/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/ext/virtuoso-bridge-lite` (abbreviated `VB/` below). Everything was read only; nothing in it was run. The license is MIT, © 2025-2026 Zhishuai Zhang, Xintian Li, Nan Sun, Lu Jie.

## 1. Layered architecture and how the model is kept apart from the tools

| Layer | Files | What it does |
|---|---|---|
| L0 Transport | `src/virtuoso_bridge/transport/ssh.py` (1810 lines), `tunnel.py`, `transfer.py`, `remote_roles.py` | **`SSHRunner` (ssh.py:325):** OpenSSH by default, Paramiko optional (`VB_SSH_BACKEND`). It reuses one connection via ControlMaster (on by default; `VB_DISABLE_CONTROL_MASTER=1` turns it off). It can keep a persistent `ssh host sh -s` shell, so N cold handshakes become 1 (ssh.py:402-421). It retries once on transient handshake errors and never on auth, host-key or DNS errors (~ssh.py:760-800). **`run_remote_task` (ssh.py:1758-1810):** upload a batch, run the command, return `RemoteTaskResult{success, returncode, stdout, stderr, remote_dir, error, timings}`. **Host roles (ADR 0001):** GUI, daemon, deployment and Spectre hosts are separate settings, each falling back to `VB_REMOTE_HOST`. |
| L1 Daemon | `virtuoso/basic/resources/ramic_bridge.il`, `ramic_bridge_daemon_3.py`, `ramic_request_recovery.py` | A SKILL file loaded into the CIW (Virtuoso's command window) starts a Python daemon via `ipcBeginProcess`. The daemon listens on 127.0.0.1 and is reached through an SSH `-L` tunnel. Requests are HMAC-authenticated and recoverable (`virtuoso/requests.py`). Each request has a `RequestHandle` (`request_id` of 32 hex, `daemon_instance`, `virtuoso_pid`; :21-28). Receipt states are `running/completed/unknown/busy/rejected` (:44). A submit waits at most 1.0 s (:51), then the client polls; while a request runs it inspects for dialogs every 5 s (:215). It never cancels or resubmits (:60-61). |
| L2 Bridge client | `virtuoso/basic/bridge.py` (`VirtuosoClient`), `models.py` | `execute_skill`. `execute_operations(commands)` joins a list into one `progn` batch (bridge.py:2030-2039). `load_il` uploads with an md5 cache. One result model: `ExecutionStatus` = SUCCESS/FAILURE/PARTIAL/ERROR; `VirtuosoResult{status, output, errors, warnings, execution_time, metadata}` plus `.ok` and `.is_nil` (models.py:12-51); `SimulationResult` (models.py:62-81). |
| L3 Domain ops | `virtuoso/ops.py`, `virtuoso/schematic/{ops,editor,planner,diagnostics,reader,manifest,netlist}.py`, `spectre/runner.py` | **Pure SKILL string builders** (`q()`, `skill_point()` with 3-decimal grid rendering, `open_cell_view`, `close_windows`). **Per-domain facades** on the client: `client.schematic/.symbol/.layout/.library/.maestro/.dialogs/.requests` (bridge.py:215-232). **`SchematicEditor` context manager:** collects commands, then on a clean exit only appends `schCheck`, `dbSave`, redraw and close, and sends everything as one batch (schematic/editor.py:103-111). **`SchematicPlanner`:** a pure-Python, deterministic, constraint-checked placement model with no EDA calls (planner.py; ADR 0002). |
| L4 Interfaces | `cli.py` (`virtuoso-bridge` start/stop/status/eval/load/inspect-dialogs/snapshot/screenshot/doctor/…), `mcp_server.py`, Python API | `mcp_server.py` is one 1821-line stdio JSON-RPC file with no MCP SDK dependency. It calls the existing APIs only ("Tools call the existing bridge APIs synchronously…", :12-13). Where the CLI already does something, MCP delegates to it, e.g. `startup` and `status` run the registered `virtuoso-bridge` entry point (:534-558). |
| L5 Knowledge | `AGENTS.md`, `skills/*/SKILL.md`, `skills/*/references/*.md`, `docs/adr/*` | Instructions for the agent, read on demand. |

**How the model is kept apart from the tools:**
- There is no LLM code anywhere. The "model" is whatever MCP or CLI client drives the bridge.
- The bridge is "policy-free" (`wrappers.py:1-6`).
- The MCP adapter is optional and only wraps existing APIs.
- Decisions about intent belong to the caller. The planner's non-goals include "inferring differential pairs or output stages from net names" (ADR 0002:93-99). The recreation guide says "the planner intentionally does not guess design intent from net or instance names" (`schematic-recreation.md:38-40`).
- The resulting split is: the LLM decides semantics, a deterministic layer realizes them and reports every relaxation, and a checker verifies. That is the split n2s wants.

## 2. MCP tool design conventions (`VB/mcp_server.py`)

**Tool inventory (26, defined at :265-441):**
- Infra: `status`, `startup`
- Lookup: `search_docs`, `lookup_skill`, `describe_skill`
- Inventory: `list_libraries`, `list_cells`, `list_pdk`, `search_pdk`, `describe_pdk`
- Edit: `new_schematic`, `add_part`, `add_wire`, `add_pin`, `build_schematic`
- Verify: `check_schematic`, `check_netlist`
- Observe: `screenshot`, `capture_session`, `read_waveform`
- Simulate: `simulate`, `simulate_many`, `run_test`, `test_results`
- Escape hatch: `evaluate` (raw SKILL, at most 64,000 chars), `load_file`

**Granularity has three tiers:**
1. **Atomic edits.** `add_part`, `add_wire` and `add_pin` each "Opens, adds, checks, saves". Every call leaves a checked, saved cellview.
2. **Batch.** `build_schematic` takes up to 200 ops (`inst/wire/pin/label`) in one session, described as "Most efficient for big circuits" (:371-380, :617-641). An unknown op raises `ValueError`.
3. **Escape hatch.** `evaluate`.

Names are engineer verbs. Old names stay callable but hidden from `tools/list` through `ALIASES` (:1503-1521), "so existing agents and transcripts never break".

**Schemas and metadata:**
- Every input schema has `additionalProperties:false`, min/max lengths, enums and `maxItems`.
- Every tool carries `readOnlyHint`, `destructiveHint`, `idempotentHint` and `openWorldHint`.
- Only `build_schematic` and `new_schematic` are `destructiveHint:true`.
- Tools are sorted by name "for prompt-cache hits" (:262-263, :439). `listChanged:false`. Page size is 50 (:66, :165-176).

**Response envelope:**
- `_text_result` (:138-149): text is capped at `TEXT_LIMIT=12000` chars with a "…[truncated]" marker. `structuredContent` is kept only if its JSON is ≤ `STRUCT_LIMIT=200000` chars; otherwise it becomes `{_truncated, hint}`.
- `_base_result` (:127-135) adds `resultType:"complete"`, `_meta.serverInfo`, `ttlMs` (default 60000) and `cacheScope` ("private" for state reads).
- `_bridge_result` (:469-483) returns the whole `model_dump`. Truncation never drops recovery metadata; a test covers this (`tests/test_mcp_adapter.py:500`).

**Each result states what it is evidence of:**
- `check_schematic`: "schCheck counts and dbSave result for this cellview; a screenshot is visual context only" (:656). Its attached picture is labelled "its cell identity is not verified" (:663-666).
- `screenshot`: "window capture only; electrical correctness requires checks and simulation" (:1462).
- Waveform chart: "This plot does not establish pass/fail" (:~1000).

**Images:**
- Inline base64 PNG with size caps: screenshot ≤ 2,000,000 B (:1464), check screenshot < 800,000 B (:662), wave chart ≤ 500,000 B. Above the cap, only the saved path is returned.
- Every image has a numeric description next to it (time range, legend colours, Y range; :952-1010).
- Pictures never cause a failure: `_editor_shot` "Never raises: pictures are bonus" (:1230-1275).

**Error semantics:**
- **(a) Tool-level errors.** `ValueError`s are returned as `isError:true` with "ERROR: …", capped at 4000 chars (:152-155, :1539-1540).
- **(b) Bridge failures.** These come back as `isError` with structured status/errors/metadata. Any other exception becomes `outcome:"unknown"` with "Do not resubmit automatically; reconcile the original operation." (:486-495).
- **(c) JSON-RPC errors are only for protocol problems:**
  - -32601: unknown method
  - -32602: bad params, unknown tool, resource, prompt or skill
  - -32603: internal error
  - -32022: unsupported protocol version (:1706-1711)
- Supported protocol versions are 2026-07-28 (`server/discover`) plus legacy `initialize` at 2025-11-25 and 2024-11-05.

**Safety:**
- **Rate limits** use a token bucket per tool per 60 s window (:94-114): simulate, simulate_many, run_test and capture_session 30; screenshot, add_part, add_wire and add_pin 60; startup 6. `VB_MCP_UNLIMITED=1` disables them.
- **Path sandbox.** `_safe_roots` covers the repo, cwd, `VB_WORK_DIR`, the PDK roots, `VB_SAFE_ROOTS` and the Cadence install; anything else is rejected (:212-252).
- **Destructive create needs `replace=true`.** The "view exists" check is put in the same SKILL batch before the `"w"` open, so no race is possible (:571-577).
- **No automatic replay.** `_AdapterClient` forces `retry_connect=False` (:33-37), and timeouts are never resubmitted (README:56-58).
- **Unsaved-cellview policy:** `refuse` (default), `save`, or `discard`. `discard` means `dbPurge`, which also clears undo checkpoints (`ops.py:129-191`).
- **Exit is only queued** through `hiRegTimer`, and `display_resources` must be explicitly `save` or `discard` (`ops.py:194-240`).
- **The editor closes only cellviews it opened,** and only when they are not `modifiedButNotSaved` (`virtuoso/editor.py:22-33`).
- **Dialogs** (`shared-ciw-dialogs.md`):
  - It never presses Enter or Cancel on its own.
  - Inspection is read-only and returns `clear` (exit 0), `blocked` (2) or `indeterminate` (1).
  - Closing a dialog needs a single-use `DialogCloseTicket`: content sha256 plus a preview PNG, valid 120 s (`dialog_actions.py:15-25`).
- **Clean stdout.** stdout is reserved for JSON-RPC via `redirect_stdout(sys.stderr)` (:1537). Tokens are redacted (:255-259).
- **Maestro.** `run_test` reads results only after confirmed completion. `test_results` needs both a session and an acknowledged history.

Skills are exposed as `skill://` resources and through `skills/list` with sha256 digests (:1632-1669). There are three canned prompts (:1595-1627).

## 3. Skills and references (progressive disclosure); netlist cleaning and checking

**How the agent's knowledge is organised:**
- **`AGENTS.md` (83 lines)** is a router:
  - the scope boundary
  - operational rules ("An uncertain request is not a failed request")
  - a "Read only the relevant references" table (:44-64)
  - a verification-honesty rule: "State separately what was tested offline and what was verified on real Cadence/PDK hardware" (:80-83)
- **Each `SKILL.md`** has `name` and `description` frontmatter with TRIGGER and NOT-trigger wording. Examples: spectre's "TRIGGER when…", optimizer's "Do NOT trigger for single-variable parametric sweeps".
- **`virtuoso/SKILL.md` (97 lines)** says "Choose the smallest interface". It ends with an operation→reference table (:74-93) and the rule "Read the branch needed for the operation; do not load the entire catalog". Behind it are 21 reference files, 5267 lines in all.
- **Gotchas carry measured numbers.** Example: Spectre `-param` is broken; timeout 600 s → 3600 s; `strobeonly` makes output ~1500× smaller (spectre/SKILL.md:95-121).
- **ADRs** record decisions and explicit non-goals.

**Netlist cleaning: the model does the cleaning; scripts only check.**
- The frontmatter says "Scripts in this skill are checkers only, not primary cleanup engines". netlist/SKILL.md:11-16: "The primary cleanup engine is semantic understanding by the model".
- **`references/cleaning.md` contents:**
  - **Circuit graph** (:10-17): nets are nodes, devices are typed hyperedges. Ports, probes and labels are strong evidence; symmetry, diode connections and feedback are consistency checks.
  - **Evidence order** (:138-144):
    1. ports and labels
    2. testbench probes and saves
    3. topology, symmetry, mirrors, feedback
    4. operating point and waveforms
    5. experience
  - **No overconfidence:** "Do not promote a weak inference into a confident semantic name"; use a review note instead (:146-147, :205-206). Weak evidence includes `M0/M1` order and file order (:198-203).
  - **Device classes:** differential input, tail, mirror reference/output, active load, CMFB path, passives (:149-162).
  - **Naming scheme**, e.g. `mn_stage1_in_vinp`, `mp_stage1_load_mirror_ref` (:176-188). After renaming, re-check symmetry (:208-211).
  - **Semantic groups** (:232-253): `input_stage`, `gain_stage`, `source`/`current_steering`, `output_driver`, `output_p/n`, `cmfb_core`, `bias_main`, `sampling_switch/reset/precharge/clock_buffer`, `dummy/tie/off_device`.
  - **Invariants to protect** (:266-277).
  - **Validation ladder** (:287-292): parser check → DC smoke run → AC/noise/transient comparison → per-device operating-point comparison. Percent delta is `(variant-baseline)/baseline*100%`.
  - **An 11-step checklist** (:333-348).
- **Checker `scripts/check_spectre_netlist.py` (328 lines):**
  - Joins `\` continuation lines into logical lines (:57-79).
  - `RANDOM_NODE_PATTERNS`: `net\d+`, `_net\d*`, bare digits, `N_.*`, `c_\d+_[np]`, `mesh_\d+`, `noxref` (:34-42).
  - `GENERIC_INSTANCE_RE = ^[MRCVIX]\d+(\\?<\d+\\?>)?$` (:44).
  - MOS keep-list: `l,w,nf,fingers,m,multi` (:19).
  - Categories and severities: `structure` (error), `dut-boundary` (warn: analyses, saves, options, includes, top-level params or elements in a DUT file), `mos-tail-params` (warn), `generic-instance` (info), `random-node` (info), `monolithic-deck` (info).
  - Modes `any/dut/tb/run`; `--format json`. Exit 0 if clean, 1 if any error, 2 with `--fail-on-issues`.
  - The MCP tool `check_netlist` wraps it with a 60 s timeout (:1353-1368).

## 4. Applying this to n2s (headless xschem/ngspice/netgen on pw-server; Claude Code via `claude -p` + MCP)

Round 6b already had `n2s.engineer.mcp_server.JobServer` and a workbench with the tools `brief, rules, draw_plan, apply_ops, show, status, finalize, edit_tcl, start, cells` (git `6867192a`; not on main). That should be kept and hardened rather than redesigned. Proposed layers:

**L0 `n2s.remote`**
- Two topologies:
  - **(A, simplest)** Run the MCP server on the server, reached over stdio-over-ssh: `"command":"ssh","args":["-T","pw-server","/media/lenovo/data2/netlist2schematic/bin/n2s_mcp.sh"]`. The script must `exec` python directly so no conda or login banner reaches stdout (VB's stdout-purity rule), with logs going to stderr or a file.
  - **(B)** Run the server locally and drive the tools through an `SSHRunner`-style runner.
- Either way, `run_remote_task` semantics apply:
  - one run directory per run: `<job>/runs/<uuid4.hex[:8]>`
  - a pid file
  - a timing record
  - a keep or clean-up policy

**L1 "daemon": not needed.**
- Run xschem as a one-shot headless process per operation: load from disk, apply a tcl batch, save, netlist, exit. Its batch flags (no-X, quit, netlist, script) need checking against the installed `xschem --help`.
- This gives "save, re-open, re-netlist after every change" by construction, and there are no GUI dialogs or session state.

**L2 clients**
- `XschemClient`, `NgspiceClient`, `NetgenClient` share one `ToolResult{status: success|failure|partial|error, output, errors, warnings, metadata{run_id, cmd, timings, files}}`.
- PARTIAL means the run failed but left output. Following VB's Spectre rule, non-empty data is not proof of success (`spectre/runner.py:~500-530`).

**L3 domain**
- `analysis`: graph, structures, an evidence and confidence level per claim (cleaning.md evidence order).
- `plan`: a deterministic planner with hard/soft rules, priorities and RELAXED/CONFLICT diagnostics. Our house rules go here: function groups, PMOS top / NMOS bottom, pairs R0/MY, mirror gate rails, bias branch at the side, signal left→right, feedback above.
- `edit`: a `SchematicEditor`-style op batch turned into one tcl script, written to a staging version.
- `verify`:
  - re-open from disk
  - re-netlist
  - netgen LVS against the source
  - compare devices, models, params and hierarchy
  - convention checks
- Run verification twice and require identical results before a version becomes deliverable. This follows the manifest-import staging pattern (`manifest.py:1495-1560`: `__vb_stage_*`, check and verify twice, install with a `__vb_bak_*` backup and rollback).
- `record`: version ledger plus transcript and token/turn usage per run.

**L4 interfaces**
- One tool registry serves the CLI, the MCP server and the API tool-calling agent (n2s.model providers: the OpenAI-compatible proxy and DeepSeek).
- Claude Code path: `claude -p --mcp-config n2s.mcp.json --strict-mcp-config --allowedTools "mcp__n2s__*" --output-format stream-json --verbose --max-turns N`. Check these flags against the installed CLI.
- Add a test that the tool layer never imports the model layer, analogous to `test_adapter_has_no_followup_feature_dependencies`.

**L5 knowledge**
- `AGENTS.md` as router.
- `skills/n2s-draw/SKILL.md` with references: `house-rules.md`, `conventions-learned.md` (dev data only), `xschem-tcl.md`, `verification.md`, `failure-gallery.md`.
- Expose them as `skill://` resources.
- Leakage gate: no test-family exemplars may appear in references, retrieval or prompts.

**Proposed MCP tool list** (stable, sorted, annotated, `additionalProperties:false`):

| Tool | Annotation | Purpose |
|---|---|---|
| `analyze_circuit` | RO | Brief: devices, nets, ports, recognised pairs, mirrors, cascodes and bias branches, each with evidence and confidence. |
| `read_netlist` | RO | Parsed deck: subckts, models, params, hierarchy. |
| `house_rules` | RO | Conventions with rule ids (or as a resource). |
| `find_exemplars` | RO | Dev-split official drawings of similar topology; refuses test families. |
| `show_version` | RO | Checks, plan and PNG for one version. |
| `diff_versions` | RO | Structural and visual delta between two versions. |
| `job_status` | RO | All versions with verdicts, budget left, and which version would be delivered. |
| `check_version` | RO, idempotent | Re-open, re-netlist, LVS, param/model/hierarchy compare, convention checks; evidence-labelled. |
| `draw_plan` | non-destructive | Full floor plan → new version. |
| `apply_ops` | non-destructive | Up to 200 ops on `base`. Requires `expect_hash`, a stale-base check of the "dedicated edit tool" kind. Returns per-op results. |
| `simulate_smoke` | non-destructive | ngspice OP equivalence of the drawing's netlist versus the source deck. |
| `edit_tcl` | non-destructive, flagged expert | Raw tcl escape hatch, sandboxed to the job dir. |
| `finalize` | destructiveHint | Delivers only a version that passed the double verify; ends the cell. |

**Conventions to carry over:**
- **Response shape:**
  - text ≤ 12k chars
  - one PNG ≤ ~1 MB, otherwise a saved path (Claude Code also caps MCP output size)
  - `structuredContent{version, base, hash, checks{lvs, erc, conventions[{rule, status, subjects}]}, evidence, files}`
- **When `isError` is set:** only when the operation itself failed (could not save, netlist or run). A non-equivalent drawing is a normal result with `deliverable:false`.
- **No silent retries:** an unknown outcome is reconciled by reading the version directory.
- **Limits:** per-tool and per-job version limits, as with VB's rate limits.
- **Sandbox:** source decks and official drawings are read-only.
- **Constant tool list:** round 6b's `JobServer.tools()` changes the list with job state (`start` only without a job; `edit_tcl` only when enabled). Keep the list fixed and refuse inside the tool instead, because changing tools mid-session breaks prompt caching.

**Design note:**
- VB's recreation default is "No wires -- only `add_net_label_to_transistor`. Same net name = same net." (`schematic-recreation.md:82`). Every terminal is a label; rules: grid 1.5, NMOS row 0, other 1, PMOS 2, pins at column −1, output at column 5 (planner.py:197-203).
- This is a ready external "label-everything grid planner" baseline arm. It contrasts directly with our contribution: the LLM decides which nets become labels and which stay wires.

## 5. MIT code worth adapting

Attribution: add an entry to THIRD_PARTY.md and a file header such as "Adapted from virtuoso-bridge-lite (MIT)". Ordered by value:

1. **`mcp_server.py` protocol and response core:**
   - `_base_result`, `_text_result`, `_tool_error`, `_rpc_error`, `_page` (:127-176)
   - `_safe_roots`, `_safe_path`, `_safe_out_dir` (:212-252)
   - `_rate_ok` (:105-114)
   - `dispatch_tool` with `ALIASES` and stdout redirect (:1503-1548)
   - `handle()` modern/legacy negotiation (:1700-1800)
   - skills extension (:1632-1669)

   Round 6b pins protocol `2025-06-18`; this upgrades it.
2. **`planner.py` constraint core:**
   - `_Assignment`/`assign()` hard/soft/priority resolution with diagnostics (:544-688)
   - `_resolve_collisions` (:851-927)
   - `_check_pair_results` (:930-968)
   - `verify_readback` and its mismatch codes (:453-541): `missing_instance, lib/cell_mismatch, position_mismatch, orientation_mismatch, terminal_net_mismatch, unexpected_instance, missing_pin, pin_direction_mismatch, unexpected_pin`

   Use it as a scaffold. Its 5 rules are too weak for reproducing official drawings.
3. **`check_spectre_netlist.py`,** retargeted to SPICE syntax (`*`, `+` continuation, `.subckt/.ends/.include/.lib/.param/.model`). Use it for dataset hygiene. Its random-node regexes also give a prior for "this net probably should not be a label".
4. **Result models:** `models.py` `ExecutionStatus`/`*Result`, and the Spectre `_build_simulation_result` status logic (runner.py:450-541) for an ngspice runner.
5. **`_wave_png`/`_append_wave_chart` (:809-1010):** a dependency-free PNG plotter that keeps per-pixel extrema, for ngspice previews.
6. **Small pieces of `transport/ssh.py`:** the ControlMaster options, the transient-error list, and `run_remote_task`. Do not vendor the whole 1810-line file.
7. **Test patterns from `tests/test_mcp_adapter.py`:**
   - stdout is not corrupted (:489)
   - discovery and tools validate against the official MCP schema (:444)
   - timeouts never replay mutations (:30)
   - large output keeps the recovery receipt (:500)

**Do not adapt:** the daemon, IPC and auth layer; the dialog guard and request recovery (we have no shared GUI; keep only the principle that an unknown outcome is not a failure); profiles and multi-host configuration; PDK search.
