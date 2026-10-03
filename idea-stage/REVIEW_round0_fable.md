# REVIEW round 0 — Netlist → analog schematic generation (DAC 2027 research track)

Reviewer: **claude-fable-5-1** (ARIS "reviewer" role: novelty check + research review), fresh context, 2026-10-02.
Inputs read directly: `RESEARCH_BRIEF.md`, `idea-stage/IDEA_REPORT.md`, `idea-stage/lit/{C,D,E}*.md`, all of
`src/n2s/` (agent, place, route, realize, extract, graph, metrics, recognize, pipeline, drawio, datasets, evals,
baselines/weave, baselines/llm_direct), `scripts/{run_bench,summarize,run_evals}.py`, `tests/smoke_e2e.py`,
git log, and the Masala-CHAI paper (E:\DAC\2411.14299v3.pdf, all 7 pages).

External verification done this session (WebSearch quota was exhausted; I used direct fetches of arXiv abstract/HTML
pages, arXiv listing searches, the Weave repo + `cli/BENCHMARK.md`, the EEschematic repo, and the NYCU page for Hsu & Lin;
dblp, Semantic Scholar and ACM DL were blocked):
- Weave (arXiv 2607.03835, S. Gulgonul, submitted 2026-07-04): confirmed. 117/117 compile + round-trip MATCH on
  Circuits-LTSpice (131 repo circuits, 117 netlisted; mean 11 / median 9 components, max 39; 86/86 of the >5-component
  circuits MATCH); 88.4% exact on 3,460 ADI demos; failures concentrated in dense multi-pin power modules. Output `.asc`,
  5,093-symbol pin table, elkjs layered layout "for left-to-right signal flow and orthogonal routing". README explicitly
  handles the 4-node (substrate-appended) MOSFET export. **No readability/aesthetic metric, no human study, no symmetry /
  diff-pair / mirror handling anywhere.** MIT; repo files dated 2026-08-19 (updated after the paper).
- Schemato (arXiv 2411.13899, Sony AI; revised 2025-06-02): confirmed. Llama-3.1-8B LoRA; 10,428 filtered circuits
  (9,907 train) from GitHub + LTspice examples, augmented to 44,995; test = 117 Circuits-LTSpice. CSR 76.07% vs GPT-4o
  63.25%; CSR-scaled GED 0.27 vs 0.15; MSSIM 0.17 vs 0.04; BLEU 22.17 vs 15.22. Quote: "for circuits with more than
  5 components, Schemato struggles to generate schematics with accurate connectivity." No code/weights.
- EEschematic (arXiv 2510.17002, Liu & Chitnis, 2025-10-19): confirmed. MLLM + 6 few-shot substructures + Visual CoT;
  3 circuits (inverter, 5T-OTA, telescopic cascode); "visual quality and structural correctness" asserted, no quantitative
  readability metric in the abstract. Repo github.com/eelab-dev/EEschematic is MIT, 61 commits, structured code (more than
  notebooks). The IDEA_REPORT's "9/10 correct; aesthetics 9/8/5 of 10 author-judged" I could not re-verify from the abstract.
- Hsu & Lin, MLCAD 2022 (DOI 10.1145/3551901.3556486, pp. 43-48): confirmed title/venue/abstract. "Comprehensive building
  block classification and reinforcement learning"; claims "higher building block compliance rate, and fewer numbers of
  wire bends and net crossings" than graph-based methods. 15 Scopus citations. No code. The AnaGlobe patent claim
  (US 12,475,291 B2) is in lit D and I did not re-verify it.
- arXiv listing sweeps (queries: "netlist schematic generation", "schematic LLM analog circuit", abstract:"schematic"+"netlist",
  "circuit schematic generation|drawing|layout", "CircuiTikZ|schemdraw|LTspice LLM"): the only 2025-2026 netlist→schematic
  generation papers are **Weave and EEschematic**. Items the report missed or should add to related work:
  - **CircuitLM** (arXiv 2601.04505, Jan 2026): multi-agent LLM generating schematics (CircuitJSON) from *natural language*.
    Not netlist-driven, but it is an "LLM draws a schematic" paper a reviewer will expect to see cited and contrasted.
  - **OmniSch** (arXiv 2604.00270): PCB-schematic understanding benchmark; finds LMMs have "brittle layout parsing". Useful
    as a caveat for any VLM-based round-trip metric.
  - **AMSnet-q** (2605.01404), AnalogRetriever (2604.23195), PCBnet (2608.27923): inverse direction; cite in one line.
  - Not checked (could not reach): **MLCAD 2026 (Sept 2026) and ICCAD 2026 proceedings/program**. A Schemato follow-up from
    Sony (same group did GENIE-ASI at MLCAD'25) is the single most plausible unseen competitor. Someone must check these two
    programs before the abstract deadline.

---

## 1. NOVELTY VERDICT: **PROCEED WITH CAUTION**

### Three closest prior works and what is / is not novel relative to each

**(a) Weave, arXiv 2607.03835 (Jul 2026) — closest in *system shape*.**
- Not novel vs Weave: netlist → editable schematic file; deterministic layout; round-trip connectivity verification with an
  exact MATCH/MISMATCH verdict; safe-mode fallback ladder; 100% verified connectivity on small/medium circuits; label (FLAG)
  fallback for hard nets. Your `pipeline.evaluate(via_drawio=True)` + `extract` is functionally Weave's verifier for draw.io.
- Novel vs Weave: (i) analog conventions as *constraints* (symmetry axis, rows by current flow, PMOS/NMOS rows, stack
  alignment, port sides) via CP-SAT rather than a generic Sugiyama layering; (ii) crossing-aware negotiated routing with
  junction semantics; (iii) any readability / convention metric at all; (iv) an LLM supplying semantic intent; (v) a
  VLM/human readability evaluation; (vi) transistor-level analog focus (Weave's corpus is RLC/BJT/IC-module demos).
- **What a DAC reviewer will write as "incremental over Weave":** "Weave already achieves 100% verified connectivity with
  an off-the-shelf layered layout. This paper adds (1) analog placement heuristics that are known from Cadence US 7,917,877 /
  Mentor US 8,504,953 (2008) and Hsu & Lin (MLCAD 2022), now written as a CP-SAT model, and (2) an LLM whose incremental
  effect over the rule engine is not isolated (the authors' own pilot says no gain on small circuits). The convention
  metrics are the placer's own objective re-measured, and the benchmark is self-built. The connectivity guarantee is not a
  contribution in 2027." That paragraph is the thing this project must make impossible to write.

**(b) Hsu & Lin, MLCAD 2022 (+ AnaGlobe patent) — closest in *goal and metrics*.**
- Not novel vs them: building-block (diff pair / mirror / cascode) classification driving placement; current-flow
  leveling (VDD top, GND bottom); maze routing minimizing bends and crossings; evaluation by **block compliance rate,
  wire bends, net crossings** — i.e. exactly the metric family the IDEA_REPORT calls "first quantitative readability
  study". That claim is false as worded and must go.
- Novel vs them: LLM for semantics (they use rules + RL), exact-by-construction connectivity + LVS-style verification
  (they report none), CP-SAT symmetry/row constraints instead of PPO on a checkerboard, scale (they are "small"), open
  benchmark + evaluator, editable draw.io output, human/VLM study. Since they have no code, your **rules-only mode is the
  de-facto Hsu-&-Lin-class baseline** and should be presented as such (with their metric definitions reproduced).

**(c) EEschematic, arXiv 2510.17002 (Oct 2025) — closest in *LLM usage*.**
- Not novel vs it: MLLM decides relative placement/orientation from recognized substructures; algorithmic wiring restores
  connectivity; iterative visual feedback (Visual-CoT ≈ your critic loop); human-editable output.
- Novel vs it: solver legalization with guarantees (their wiring can still fail), 3 circuits → hundreds, quantitative
  metrics, baselines, multiple backbones, cost reporting.

(Schemato is a 4th: fine-tuned LLM emitting `.asc`; your LLM-direct baseline reproduces its failure mode. Cite its numbers
on Circuits-LTSpice; do not re-implement.)

### Net assessment
The *combination* (LLM intent → CP-SAT convention-aware placement → verified routing → metric-gated critique) is not
published, and the evaluation gap (no readability metrics, no human/VLM study, no analog conventions in Weave; no scale in
EEschematic) is real. But each component has close prior art, so novelty will be judged on **evidence that the LLM layer
and the convention layer each buy measurable readability** — not on the architecture. If the ablations show the LLM adds
nothing significant beyond rules, the honest paper is "a verified convention-aware schematic generator + the first
readability benchmark", which is still submittable (EDA6.4) but weaker at AI1.2.

---

## 2. CRITICAL REVIEW (as a DAC reviewer, assuming the plan is executed as described)

**Score: 5.5 / 10 as currently planned** (borderline reject at a 20-25% venue). With the minimum experiment set below
executed and the integrity fixes applied, I would expect 7/10 (weak accept). Confidence: medium-high on the code,
medium on the literature (see unverified items above).

### Top weaknesses (ordered by how a reviewer would weigh them)

1. **Circular convention metrics (evaluation-integrity, must fix).** `metrics.conventions()` scores symmetry, flow_down,
   rail_orientation, stack_aligned and signal_flow against structures from `recognize()`; `place.py` enforces the *same*
   structures as hard constraints (`r[a]==r[b]`, `x[a]+x[b]==A2`) or heavy costs (`W_ORDER=60`, `W_SYM=40`, `W_STACK=8`,
   `W_PORT`). So `convention_score≈1.0` for rules/agent is tautological, and Weave/ELK lose by construction. The docstring
   says "method-independent" — it is independent of the *LLM*, not of the *method*. A reviewer will say: "you optimized the
   metric you report." Fix: (i) present convention metrics as *design-objective satisfaction* (secondary), never as the
   headline; (ii) headline readability must come from sources the placer does not see: human pairwise preference, VLM
   round-trip readability, and agreement with textbook reference drawings (relative device positions in Masala-CHAI images /
   AMSnet 2.0 positional data); (iii) report the convention scores for the *reference textbook drawings* so readers can see
   the metric actually tracks expert practice (if textbook drawings score ~1.0 and Weave ~0.5, the metric is validated).

2. **LLM contribution is unisolated and may be negligible.** Pilot: "on small circuits no gain"; the medium/large gain is
   two anecdotes (ag0001, ag0777). Plan weights are soft and small (`W_PLAN=6` vs `W_ORDER=60`), and the planner is given
   `_hints()` — the rule engine's own structures — so the LLM is partly echoing the rules. Also `run_agent` is best-of-
   (1 + rounds) with `score()` as selector while `rules`/`weave`/`direct` are single-shot (`run_bench.py`). Any gain could be
   "more search on the reported metric", not "semantics". Required: matched-budget ablation (rules with N CP-SAT seeds +
   same `score()` selection vs agent with N plans), LLM-without-hints, and per-tier paired statistics.

3. **Benchmark is self-made and not shared with prior work.** `datasets.py` has AnalogGenie (AG) topologies, ALIGN examples
   and 2 hand-made circuits. `run_bench.py --set ltspice` calls `D.circuits_ltspice()`, which **does not exist**; the
   `human` method needs `item["ref_schematic"]`, which no loader provides. So there is currently no head-to-head on
   Circuits-LTSpice (Weave/Schemato's set) and no human-reference comparison. AG circuits have no reference drawing and
   their net names drive `classify_port` (regex on "in/out/bias/clk") — a name leak: renaming nets changes placement and the
   signal_flow metric. Reviewers from EDA6 will also ask for *real* designs (ALIGN has them; use them).

4. **No human study; the VLM judge is primed.** `evals.JUDGE_PROMPT` enumerates exactly the conventions the method
   optimizes ("PMOS above NMOS, mirror-symmetric...") — the judge is told what to prefer. Use a neutral prompt ("which would
   you put in a design review / textbook?") as the primary judge, keep the criteria-listed prompt only as a secondary
   analysis, and calibrate against humans (VisJudge-Bench: GPT-5 correlates only 0.43 with experts). DAC criterion 3
   ("automation of manual effort") is unaddressed without a human.

5. **Baseline set is weak/unfair as coded.**
   - `llm_direct` (LLM emits pixel coordinates) is a strawman; the credible LLM baseline is EEschematic-style relative
     placement + algorithmic wiring. EEschematic needs Gemini, which your endpoint list lacks → you will re-implement its
     prompts on GPT-6/Claude; say so explicitly.
   - Weave: `to_ltspice_netlist` emits 4-node M lines; if Weave picks the 3-pin symbol for any device, `asc_to_schematic`
     maps it to `_lt3` (bulk := source) and `exact_strict` fails although Weave's own verifier says MATCH. `weave_self_match`
     is recorded — **always report it next to your strict/nobulk numbers**, and investigate any disagreement before
     publishing a Weave failure rate.
   - Weave uses FLAGs for named nets; `n_labels` then penalizes a stylistic choice. Report labels, but do not fold them into
     a composite that is used to rank methods.
   - Missing cheap baselines: raw elkjs/ELK on the pin graph (direction=DOWN, partitions for rails) and netlistsvg with a
     MOSFET skin. Without them, "generic graph layout ignores conventions" is asserted, not shown.
   - Hsu & Lin: no code; re-implement their three metrics and present rules-only as the proxy, clearly labeled.

6. **Crossing metric is definition-inconsistent.** `metrics.readability()` counts only H×V interior crossings; oblique
   segments (which only LLM-direct produces) are never counted as crossings, so the weakest baseline is *under*-penalized
   on the primary readability metric while being penalized elsewhere. Use general segment intersection. Also `route.py`
   reports its own `res.crossings` (cell-based) — use one definition in the paper.

7. **The "100% exact" guarantee is partly bought with labels.** Unroutable nets become net labels (`realize.py`
   leftovers path) and the pitch ladder spreads the drawing. That is legitimate (Weave does the same with FLAGs), but the
   paper must report `n_labels`, `area_per_dev`, and `ladder` level alongside exactness, or 100% looks free.

8. **Pilot numbers are unverifiable from the repo.** `results/` is empty; `runs/pilot2` is on the server and marked
   "pending". The IDEA_REPORT quotes "100% strict on 91 AG circuits", "crossings S 0.36 / M 6.1 / L 16.8 / XL 46.5",
   "LLM-direct 12%/0%". Commit a `results/*.jsonl` summary before anything is claimed in writing.

9. **Scope vs 6 pages.** Method + benchmark + 6 convention metrics + VLM round-trip + pairwise + data-engine use case +
   draw.io tooling is 2 papers. See §3.

Things that are **correct and should stay**: the geometric extractor (`extract.py`) ignores the writer's `n2snet` tags and
derives nets purely from pin coordinates / wire polylines / dots / labels — that is a real LVS-style check of the
deliverable; strict mode keeps bulk and MOS D/S permutability (netgen-style) — correct; the routing rules (no 4-way
junctions, crossing only where both nets pass straight, dot at every T) match AMSNet/Masala-CHAI reading conventions;
the critic accepts only metric-improving revisions (monotone) — correct design, just disclose the selection; the
`score()` docstring already says it must never be used to compare methods — good, keep that discipline in the paper;
cost accounting (tokens, latency, cached flags) is already instrumented — report it, almost nobody does.

### Minimum experiment/analysis set to make it acceptable

**Datasets (freeze by ~Oct 16):**
1. **Circuits-LTSpice 117** (implement `D.circuits_ltspice()`): correctness head-to-head with Weave (and Schemato's
   published numbers). This is non-negotiable; it is the only shared benchmark.
2. **Analog transistor-level set, tiered by device count** (S ≤10, M 11-25, L 26-45, XL >45): ≥30 per tier from AnalogGenie
   (120+), plus **all runnable ALIGN real designs** (flattened; label them "industrial-style"), plus **≥25 textbook circuits
   with reference drawings** (Masala-CHAI images or AMSnet 2.0 positional data) for reference-agreement and the human study.
3. **Perturbed variants** of 2.: renamed nets/devices, shuffled lines → shows robustness and exposes the `classify_port`
   name dependence (report the drop honestly or fix it with LLM-provided port roles).

**Baselines (≥5):** Weave (strict + nobulk + `weave_self_match`), raw ELK layered on the pin graph, rules-only (ours w/o
LLM = Hsu-&-Lin-class), LLM-direct (2 backbones), EEschematic re-implementation (S/M tiers at least), Schemato numbers
quoted on Circuits-LTSpice only.

**Metrics:** exact (strict, nobulk); crossings (general intersection), bends, wirelength/dev, area/dev, labels; convention
satisfaction (secondary, with the textbook-reference values printed in the same table); reference agreement (fraction of
device pairs whose left/right and above/below relation matches the textbook drawing); VLM round-trip exact/F1 with **two
readers from different vendors**; blind pairwise preference with a **neutral** prompt, both orders, ≥2 judges; **human
study**: ≥5 analog designers (3 minimum) × ≥30 circuits, pairwise ours-vs-Weave and ours-vs-rules, Krippendorff's α, sign/
binomial test, plus judge-vs-human agreement. Cost: $, tokens, LLM calls, wall-clock per tier vs Weave runtime.

**Ablations (one table, strong + weak backbone):** rules-only; LLM plan without hints; plan without critic; critic text-only
vs visual; rounds 0/1/2/4; matched-budget best-of-N rules (same `score()` selection); no symmetry constraints; no rip-up/
reroute; no block constraints. **Statistics:** 3 seeds (CP-SAT seed) × n=3 samples at stated temperature, mean ± std,
paired Wilcoxon on per-circuit crossings/bends vs each baseline, pass@1 for exactness.

**Scalability figure:** exactness, crossings, labels, CP-SAT time and LLM tokens vs device count to ≥100 devices (ALIGN
flattened designs; one hierarchical case drawn with sub-symbols).

**Integrity fixes to make before any run is reported:** neutral judge prompt; general crossing definition; report
`weave_self_match`; declare convention metrics as objective-satisfaction; disclose best-of-N selection and give
baselines the same budget in the main table; commit result summaries.

---

## 3. Framing / title / contributions for DAC 2027; what to cut

**Category:** AI1.2 primary only if the LLM ablation is positive and significant; otherwise **EDA6.4 primary** (analog CAD
reviewers value the verified placer/router and real designs more than agent framing) with AI as secondary area.

**Title directions (pick one spine; avoid "agent" unless the LLM effect is proven):**
- "Correct-by-Construction, Convention-Aware Analog Schematic Generation from SPICE Netlists"
- "From Netlist to Readable Schematic: Verified Convention-Aware Layout with LLM Semantic Intent"
- "SchemaBench: Measuring and Improving Readability of Automatically Generated Analog Schematics" (benchmark-led variant)

**Contribution bullets (exactly three, each measurable):**
1. A netlist→schematic generator that is **exact by construction** (LVS-style re-extraction from the emitted file) and
   **encodes designer conventions as CP-SAT constraints**; an LLM supplies discrete semantic intent (blocks, order, symmetry,
   labels) that the solver legalizes and a metric-gated critic refines. State the measured effect of each layer.
2. The first **readability benchmark + evaluator** for netlist→schematic: tiered real/textbook/generated circuits,
   crossing/bend/area metrics, convention satisfaction, reference agreement, VLM round-trip, and a human preference study —
   released.
3. Results: 100% verified connectivity matching Weave on Circuits-LTSpice; X% fewer crossings and Y% human preference over
   Weave/ELK on transistor-level circuits up to N devices; cost $Z / T s per schematic.

**Positioning sentences to include:** "Verified connectivity is necessary but no longer sufficient (Weave achieves it);
our contribution is readability under analog conventions, measured against human judgement." And one honest sentence on
Hsu & Lin: same goals, pre-LLM, no public code; our rules-only mode is the closest reproducible proxy.

**Cut (6 pages + 1 reference page, 6.5 weeks):**
- The "data engine for image→netlist" use case (one sentence in future work).
- GED-compatibility machinery and the Riesen-Bunke bound (one line: "exact isomorphism; GED only for Schemato comparison").
- Six convention metrics → report 3-4 (symmetry, flow/rails merged, stack alignment, signal flow); keep code for all.
- draw.io format details and headless export — one sentence; it is engineering, not contribution.
- The VLM critic *if* the ablation shows no significant gain — report the negative result in one line rather than carry a
  component that reviewers will attack.
- All "first" claims except "first readability benchmark/human study for this task" (verifiable).
- More than 4 backbones; 2 closed + 2 open (DeepSeek + one open 7-32B via the server) is enough.
- Per-tier breakdowns of everything; one main table (tier × method × {exact, crossings, labels, pref, cost}) + one ablation
  table + one scalability figure + one teaser/case-study figure.

**Risk notes on the timeline:** EEschematic re-implementation and the human study are the two long poles; start both in week
1. Check the MLCAD'26/ICCAD'26 programs before Nov 11.

---

## 4. Bottom line

**Proceed — with caution:** the idea is submittable only if the paper leads with readability evidence that the placer
cannot game (human preference, reference agreement, round-trip) and isolates the LLM's effect at matched budget; otherwise it
reads as "Weave + 2008 patents in CP-SAT" and will be scored incremental.
