# Topic C survey: multi-LLM collaboration, critic loops, verifier-in-the-loop and experience accumulation (2023-2026)

Written 2026-10-18 by a Claude Opus 5.5 survey subagent for round 4 (governing goal: `refine-logs/round4/GOAL.md`, section 五).
Question this survey answers: **under which conditions do feedback loops, reviewer agents, multi-LLM collaboration and
experience memories produce real, verifiable gains, and what must the round-4 Designer-Reviewer design respect?**

**Verification protocol.**
- Every arXiv ID was resolved through the arXiv API (titles and full author lists below come from it).
- Venues were checked against the arXiv comment or journal-ref, OpenAlex records, or official proceedings and conference pages.
- GitHub repositories were checked through the GitHub API.
- Key implementation claims were checked by reading the code (Section 4).
- DBLP returned a bot-check page and Semantic Scholar was rate-limited, so neither was used.

**Legend.**
- [V]: paper and venue verified.
- [V-arXiv]: paper verified, but it is only a preprint, or its venue could not be confirmed.
- (recalled): a detail taken from memory of the paper and not re-checked in this session. Treat it as UNVERIFIED until checked.

**Relation to other surveys (no duplication).**
- `idea-stage/lit/D_method_foundations_tooling.md` §3 already covers MatPlotAgent, VisJudge-Bench, VLMs-are-Blind, SpatialEval, AutomaTikZ, DeTikZify, TikZero, StarVector, VGBench, DiagrammerGPT, LayoutGPT, Holodeck and LayoutVLM. They are cited here only by name.
- `refine-logs/round4/survey/llm_analog_design.md` (Topic B) covers the analog agents in depth: AnalogCoder(-Pro), AnalogXpert, AnalogAgent, AnaFlow, AgenticSizing, CircuitLM, MultModLM, Masala-CHAI and others. It also gives a budget-matched LLM-vs-non-LLM table (§10.4).
- For analog papers, this file adds only the feedback and memory **mechanism** details that Topic B does not cover.

---

## 0. Bottom line for round 4

1. **The gain comes from the verifier, not the reviewer persona.**
   - Across code, planning, RTL and charts, iterative loops help reliably only when the feedback comes from a **sound external signal**: a compiler, simulator, formal checker, solver, environment state or rendering compared against a target.
   - Intrinsic self-critique and LLM reviewers without a tool behind them give zero or negative gains. The evidence:
     - LLMs-cannot-self-correct (ICLR'24)
     - Kamoi (TACL'24)
     - Stechly (ICLR'25)
     - Valmeekam'23
     - Olausson (ICLR'24)
     - Self-[In]Correct (AAAI'25)
     - Pride & Prejudice (ACL'24)
     - VISCO (CVPR'25)
   - Stechly et al. add that **re-prompting with only a sound verifier's verdict keeps most of the benefit** of elaborate critique.
2. **Most multi-agent gains are ensembling gains.**
   - Under equal compute, debate or discussion rarely beats self-consistency or majority voting (Smit ICML'24; Wang ACL'24; Zhang'25; Choi NeurIPS'25).
   - Choi et al. prove that debate alone is a martingale, so it does not raise expected correctness.
   - Heterogeneous models are the one consistent positive.
   - Cemri (NeurIPS'25) lists "task verification" among the three failure categories of multi-agent systems (MAS).
3. **Imperfect verifiers cap the gain.**
   - With a false-positive-prone verifier, resampling has a hard accuracy ceiling, and the optimal number of attempts is often under 10 (Stroebl'24).
   - Without automatic verification, voting and reward models plateau (Brown'24).
   - For visual code, imperfect VLM verifiers still reach F1 ≤ 0.815. They help weak generators more than strong ones (Reux'26).
   - LLM judges agree with humans close to zero on hardware schematics (MultModLM'26) and perform near random on hard pairs (JudgeBench, ICLR'25).
4. **Experience memories pay off only when they are verifier-gated and retrieved by mechanism, not by text similarity.**
   - MechMem-RTL'26: verified-record memory solves 180/288 task-model pairs, against 109 for plain feedback repair and 107 for similarity RAG.
   - Verilog-Evolve'26 (validation-gated skill evolution) and Dr. RTL'26 (tool-evaluated, group-relative skill learning) follow the same pattern.
   - AnalogCoder archives only subcircuits that passed its simulation checks, together with their measured specs.
   - Negative control: in Analog Design Bench'26, **general skill documents gave little benefit and sometimes hurt**, while a task-matched reference topology added +18.7 pp.
5. **An LLM prior only shows value where search is not saturated and where the metric measures what the LLM contributes.**
   - Gains appear as **sample efficiency at matched budget**: EXPLORE MLCAD'26 reaches 65% vs 33% for sampling-and-filter at the same simulator budget.
   - "Greedy is a strong default" ('26): round 1 delivers most of the improvement, and a second LLM adds nothing.
   - Zhang PPSN'24: an LLM without search is insufficient, and progress claims rested on weak baselines.
   - ANCHOR shows ties at J = 0 and a 1/8/2 win/tie/loss record. Together with the round-4 ground-truth observation that J does not register designer conventions, this means **the current experiment cannot reveal LLM value even if it exists**. The problem is the objective and the ceiling, not only the LLM's design.
6. **Implications for ANCHOR.**
   - The electrical verifier already makes ANCHOR an LLM-Modulo system (Kambhampati ICML'24). Its source-of-truth oracle (the netlist) is legitimately available at generation time. That is a real strength compared with RTL agents that consume benchmark golden testbenches inside the loop (MAGE config `use_golden_tb_in_mage`; ChipMATE's critique).
   - The missing piece is a **verifiable readability and convention signal**. Without one, any Designer-Reviewer loop optimizes an unverified judge and drifts. PaperBanana-Interact'26 reports exactly this "quality drift" and "forgetting".

---

## 1. Principled conditions for real, verifiable gains

Each condition gives the evidence (details in §3) and what it means for ANCHOR.

**C1. Sound external feedback beats self-judgment.**
- Intrinsic self-correction does not improve reasoning and sometimes degrades it (Huang ICLR'24).
- The critical survey finds no successful self-correction from prompted-LLM feedback except in tasks unusually suited to it. Self-correction works with reliable external feedback or large-scale fine-tuning (Kamoi TACL'24).
- In Game of 24, graph coloring and STRIPS: self-critique causes collapse, a sound verifier brings big gains, and the content of the critique barely matters (Stechly ICLR'25; Valmeekam'23).
- CRITIC (ICLR'24) works because the critique is tool-interactive.
- EDA versions of the same pattern:
  - AutoChip/TODAES'25 (compiler and simulator)
  - RTLFixer DAC'24 (compiler log + RAG)
  - VerilogCoder AAAI'25 (AST waveform tracer)
  - MAGE DAC'25 (simulation mismatch ranking)
  - MEIC ICCAD'24 (compiler and simulator)
  - AnalogCoder AAAI'25 (operating-point and function checks)
- ANCHOR: the Reviewer must be the deterministic verifier plus a metric/violation report. An LLM may *explain or propose* but never *accept*.

**C2. Compare against budget-matched resampling and voting, because that is where most "collaboration" gains go.**
- Debate does not reliably beat self-consistency, and it is sensitive to hyperparameters (Smit ICML'24).
- A single agent with a strong prompt roughly matches the best discussion setup (Wang ACL'24).
- Voting explains most of the gain attributed to multi-agent debate (MAD) (Choi NeurIPS'25).
- Across 5 MAD methods × 9 benchmarks × 4 models, MAD often loses to CoT/SC (Zhang'25).
- Self-repair gains are modest once cost is counted (Olausson ICLR'24).
- EDA feedback beat zero-shot consistently only with GPT-4o, by +5.8% at best (AutoChip TODAES'25).
- Vote performance can be non-monotone in the number of calls (Chen NeurIPS'24).
- ANCHOR: every Designer-Reviewer arm must be compared with (a) strong no-LLM search at the same number of solver or verifier evaluations and wall-clock, and (b) the same LLM resampled without feedback.

**C3. Verifier precision bounds the attainable gain.**
- False positives impose an accuracy ceiling on resampling (Stroebl'24).
- Coverage scales log-linearly with samples, but that converts into accuracy only with automatic verification; otherwise voting and reward models plateau (Brown'24).
- Accurate verification matters most for strong models because it prevents premature acceptance (Reux'26).
- ANCHOR's electrical verifier is sound for its contract. Readability judges are not. Any loop that optimizes readability with an LLM or VLM judge inherits that judge's error rate.

**C4. The judge must not be the generator.**
- LLMs recognize and favor their own outputs (Panickssery NeurIPS'24).
- Self-refinement amplifies self-bias. Accurate external feedback removes it (Xu ACL'24).
- Models are not better at discriminating their own alternatives than at generating them (Jiang AAAI'25).
- Model heterogeneity is the one reliable improvement to MAD (Zhang'25).
- ARIS uses cross-family reviewers by default for this reason.
- ANCHOR: if an LLM or VLM reviewer is used at all, it must come from a different family from the Designer and must use pairwise, position-swapped comparisons. The MLLM-as-a-Judge (ICML'24) finding is that pairwise judgments are human-like while scoring and ranking diverge. The reviewer must be calibrated against human or ground-truth labels, with agreement reported.

**C5. Feedback must be localized, actionable and grounded.** The value lies in the tool that turns a verifier verdict into a localized diagnosis:
- AST waveform tracing (VerilogCoder ablation: +27.5 pp together with the planner; 66.7 → 94.2%)
- MAGE's state checkpoints
- SeqFeed'26: event-addressable, dependency-traceable, iteratively queryable feedback
- VISCO's LookBack (+13.5%)
- Reux'26: feedback helps only when it pinpoints issues, is actionable, complete and grounded

For ANCHOR, the verifier and metric diff should name the offending net, pin, crossing, bend, symmetry pair or label conflict. Deterministic repair operators should be tried before asking an LLM.

**C6. Multi-turn and multi-agent loops need monotone acceptance and memory of the best state.**
- Observed failures:
  - error propagation across agent hand-offs (CoopetitiveV'24, VeriMoA'25)
  - "semantic drift" (Veri-Sure'26)
  - quality drift and forgetting over turns (PaperBanana-Interact'26)
  - inter-agent misalignment and missing verification (MAST, NeurIPS'25)
- Remedies that work:
  - keep-best archives (VeriMoA quality-guided caching; MAGE candidate ranking)
  - backtracking (ChipMATE)
  - incremental, structured updates instead of rewrites (ACE, ICLR'26)
- ANCHOR: accept a revision only if it is verified and the target objective improves on the Pareto front. Keep a candidate archive, and never let the LLM rewrite already-verified geometry wholesale.

**C7. Experience accumulation must be verifier-gated, structurally keyed and tested on held-out inputs.**
- Positive results:
  - MechMem-RTL'26 injects a past record only when the deterministic verifier evidence matches the stored trigger: 180 vs 109/107.
  - Voyager admits skills after self-verification.
  - AWM (ICML'25) induces workflows only from trajectories its evaluator judges successful.
  - AnalogCoder and AnalogCoder-Pro archive only verified subcircuits.
  - Verilog-Evolve'26 uses validation-gated skill evolution.
  - Dr. RTL'26 compares parallel rewrites under an industrial tool and distills 47 pattern-strategy entries.
- Negative results:
  - Generic skill documents give little benefit or even hurt (Analog Design Bench'26).
  - Self-curated memories can collapse or drift (ACE: "brevity bias", "context collapse").
- ANCHOR: a library of *verified, convention-satisfying motif → arrangement templates*, keyed by subcircuit graph isomorphism rather than by text. It is admitted only when the drawing verifies and beats the no-LLM baseline on the reference-based metric, and evaluated on circuits held out by source.

**C8. An LLM prior helps search efficiency and coverage, not final quality at saturation.**
- An LLM alone is insufficient and needs search, while reported gains varied widely and rested on weak baselines (Zhang PPSN'24).
- Greedy hill climbing with an LLM proposer matches simulated annealing, population methods and a second LLM; round 1 gives most of the gain (Li'26).
- An LM prior inside MCTS beats sampling-and-filter at equal simulator budget: 65% vs 33% success (EXPLORE MLCAD'26).
- In FunSearch and AlphaEvolve, the LLM is a mutation operator inside evaluator-driven evolution.
- The ML-for-CO gap to classical solvers persists (FrontierCO ICLR'26).
- Topic B §10.4 reaches the same conclusion for analog sizing.
- ANCHOR: report evaluations-to-target, the share of final winners that come from the LLM, and performance on non-saturated (large) circuits. Do not report only final J on small circuits where both arms reach J = 0.

**C9. On objectives without a verifiable signal, an LLM or VLM judge loop is not evidence.**
- LLM judges agree with humans at near-zero kappa on schematics (MultModLM'26).
- GPT-4o is near random on JudgeBench (ICLR'25).
- Judges vary by property and expertise (Bavaresco ACL'25).
- 12 bias types are quantified (CALM'24).
- Prior survey: VisJudge gives GPT-5 a correlation of 0.428 with experts.
- ANCHOR: the readability and convention signal must be made verifiable by:
  - (a) reference-based metrics against designer drawings (ALIGN ships 4 designer schematics, see `round4/LOG.md`; Masala-CHAI, AMSnet 2.0 positions)
  - (b) deterministic convention checks (rail ordering, mirror axes, stacked latch-over-preamp, differential symmetry, abstraction of op-amps and switches)
  - (c) a task-based human comprehension study

  A VLM judge is acceptable only as a calibrated, secondary, pairwise signal.

**C10. Oracle leakage and evaluation hygiene.**
- MAGE consumes the benchmark's golden testbench when it is provided (`use_golden_tb_in_mage: True`; the TB prompt says "If the golden testbench contradicts the input_spec, ALWAYS FOLLOW the golden testbench").
- The evaluation section of VerilogCoder also uses the golden testbench. ChipMATE'26 explicitly criticizes the assumption that a golden testbench exists at generation time.
- ANCHOR: the electrical oracle is legitimate at generation time because the spec *is* the netlist. Say this in the paper. Never feed designer ground-truth drawings into the loop for circuits that are also used to evaluate the reference-based metric. Split by source.

---

## 2. Round-4 design rules derived from C1-C10

### 2.1 Designer-Reviewer as an LLM-Modulo loop

1. The **Designer** (LLM) emits a discrete arrangement-constraint plan for CP-SAT, as today: rows, orders, symmetry pairs, groups, label and wire choices.
2. **Solver plus deterministic verifier.** CP-SAT produces the drawing, and the saved-file verifier checks connectivity and parameters (sound).
3. The **Critic** is deterministic. It produces a structured violation and metric report:
   - crossings and bends, with the nets involved
   - symmetry-pair violations
   - convention-rule violations (C9b)
   - label conflicts
   - deltas on the reference metric where ground truth exists (development split only)
4. **Optional semantic reviewer** (LLM or VLM): a different model family, pairwise A/B with position swap, used **only to propose** edits or to break ties within Pareto-equivalent sets. It is never the acceptance criterion. Its agreement with human or ground-truth labels is measured and reported.
5. **Acceptance.** A candidate is accepted only if it is verified and Pareto-improving on {electrical pass, convention violations, reference metric (development), X, Lw}. Keep the archive and allow backtracking.

### 2.2 Mandatory controls (otherwise reviewers will attribute gains to voting or compute)

- No-LLM strong search at an equal number of solver and verifier calls, and at equal wall-clock (already partly done as "latency allowance").
- The same LLM resampled K times without feedback, with deterministic selection (best-of-K).
- Verifier-verdict-only re-prompt (pass/fail plus violation count, no explanation). This is Stechly's ablation and tests whether critique *content* matters.
- Random or rule-perturbed proposals in the same constraint fields. This separates semantic content from mere diversity.
- Same-family vs cross-family reviewer (self-preference test).
- Library on/off, and library vs a generic expert-knowledge document (Analog Design Bench's negative control).
- Report success or Pareto rank vs rounds (1/2/3/5), tokens and cost, and evaluations-to-target. Include seeds and paired tests.

### 2.3 Where an LLM can plausibly add verifiable value (prioritized)

- Recognizing functional blocks and their *drawing conventions* (op-amp or switch abstraction, latch-over-preamp, differential axis), because J does not encode these. Value appears only once C9 (a)/(b) metrics exist.
- Proposal efficiency on large, non-saturated circuits (ALIGN filter, VCO hierarchy): fewer evaluations to reach the best-known Pareto point.
- A verified motif-template library that transfers across circuits, used as a warm start for CP-SAT. Measure it on held-out sources.

### 2.4 What not to do

- Multi-persona debate over drawings.
- A VLM counting crossings or checking connectivity (VLMs-are-Blind; compute these in code).
- Using the same model as Designer and Reviewer.
- Accepting edits on a VLM score.
- Unbounded loops without keep-best.
- Free-text "lessons" memories without verification gating.

---

## 3. Paper notes

Format: problem / core idea and method / data and metrics / key results / limitations and relevance / code.

### 3.1 EDA: verifier-in-the-loop RTL generation and debugging

**AutoChip: Automating HDL Generation Using LLM Feedback** — S. Thakur et al., arXiv 2311.04887 (2023) [V-arXiv]. Journal version: **J. Blocklove, S. Thakur et al., "Automatically Improving LLM-based Verilog Generation using EDA Tool Feedback", ACM TODAES 2025** [V] (arXiv 2411.11856).
- Problem: one-shot Verilog generation ignores the compile and simulate debug cycle.
- Method: conversational LLM loop fed with Icarus Verilog compile errors and simulation mismatch messages. The TODAES version adds model mixing, with cheap models early and GPT-4o at the end.
- Data: HDLBits (2023); VerilogEval (TODAES). Metric: success rate and cost.
- Results:
  - 2023: compiler context gives "24.20% more accurate Verilog".
  - TODAES: tool feedback beats zero-shot consistently **only with GPT-4o**. Best case +5.8% successful designs at 34.2% lower cost. Mixing models gives equal success at 41.9% lower cost.
- Relevance: an honest negative finding. External feedback helps only strong models, by a few points (C2).
- Code: https://github.com/shailja-thakur/AutoChip

**RTLFixer: Automatically Fixing RTL Syntax Errors with LLMs** — Y.-D. Tsai, M. Liu, H. Ren (NVIDIA), DAC 2024 [V].
- Problem: about 55% of errors in LLM Verilog are syntax errors.
- Method: ReAct agent plus RAG over a human-expert error-guidance database, using compiler logs as feedback.
- Data: 212 erroneous implementations derived from VerilogEval.
- Results: 98.5% of compile errors fixed. Pass@1 +32.3% (VerilogEval-Machine) and +10.1% (Human).
- Relevance: compiler-grounded feedback plus retrieved expert hints. The verifier is sound but syntax-only.
- Code: https://github.com/NVlabs/RTLFixer (MIT).

**VeriAssist: Towards LLM-Powered Verilog RTL Assistant: Self-Verification and Self-Correction** — H. Huang, ..., J. Zhao, arXiv 2406.00115 (2024) [V-arXiv; venue not confirmed].
- Method: generate RTL plus testbench, then "self-verification" by walking through the code step by step against test cases, then self-correction from compile and simulation logs.
- Results: qualitative improvements on benchmark suites. Numbers not extracted.
- Relevance: mixes an LLM "mental simulation" with a real simulator. The simulator is the sound part. The same group later built MAGE.

**MEIC: Re-thinking RTL Debug Automation using LLMs** — K. Xu et al., ICCAD 2024 [V].
- Method: fine-tuned debug agent plus an LLM *scoring* agent that ranks candidates. An iterative loop with compiler and simulator validation keeps the highest-scoring candidate.
- Data: 178 RTL errors (released).
- Results: 93% syntax and 78% functional fix rate; up to 48× faster than engineers.
- Limitations: the LLM scorer rates readability and robustness, an unverified judge used for selection.
- Code: anonymous.4open.science link (UNVERIFIED that it is still live).

**AIvril: AI-Driven RTL Generation With Verification In-The-Loop** — M. ul Islam et al., arXiv 2409.11411 (2024) [V-arXiv].
- Method: multi-agent syntax-correction and functional-verification loop, LLM-agnostic.
- Data: VerilogEval-Human. Results: about 2× code quality vs prior work; 88.46% of verification objectives met.

**VerilogCoder: Autonomous Verilog Coding Agents with Graph-based Planning and AST-based Waveform Tracing Tool** — C.-T. Ho, H. Ren, B. Khailany (NVIDIA), AAAI 2025 [V].
- Problem: functional-error debugging needs localized temporal evidence.
- Method:
  - AutoGen multi-agent system with a Task-and-Circuit-Relation-Graph (TCRG) planner.
  - Tools: syntax checker, simulator, and an AST-based waveform tracer that backtraces mismatching signals through the AST.
- Data: VerilogEval-Human v2. Metric: pass rate.
- Results: 94.2% with GPT-4 Turbo; 67.3% with Llama3. Ablation (paper Table 2): planner1 without the tracer 66.7%; planner1 with the tracer 78.2%; TCRG without the tracer 74.4%; TCRG with the tracer 94.2%.
- Relevance: the tool that localizes the verifier verdict brings the largest gain (C5). The evaluation uses the golden testbench (C10).
- Code: https://github.com/NVlabs/VerilogCoder (Apache-2.0; bundles AutoGen).

**MAGE: A Multi-Agent Engine for Automated RTL Code Generation** — Y. Zhao, H. Zhang, H. Huang, Z. Yu, J. Zhao, DAC 2025 [V].
- Method:
  - Agents: testbench generator, RTL generator, simulation judge (decides whether the TB or the RTL is wrong), RTL editor.
  - High-temperature candidate sampling (T = 0.85, n = 20) ranked by **simulation mismatch count**.
  - Verilog-state checkpoints for targeted debugging.
- Data: VerilogEval-Human v1/v2 with Claude 3.5 Sonnet.
- Results:
  - 95.7% on v2, 23.3 points above vanilla Claude-3.5.
  - Ablation: high vs low temperature 94.8/95.7 vs 89.1/93.6 (Human/v2).
  - Vanilla 72.4% → single-agent 83.9% → multi-agent 93.6% (v2, low temperature).
  - **No isolated ablation** of checkpoints or the judge.
- Limitations: §4 shows the golden TB is consumed in the loop when available (C10).
- Code: https://github.com/stable-lab/MAGE (MIT).

**CoopetitiveV: LLM-powered Coopetitive Multi-Agent Prompting for High-quality Verilog Generation** — Z. Mi et al., arXiv 2412.11014 (2024) [V-arXiv].
- Problem: single-agent "degeneration" and cooperation-only error propagation.
- Method: agents both cooperate and compete.
- Results: pass@10 of 99.2/99.1 (VerilogEval Machine/Human); RTLLM 100% syntax and 99.9% function pass@5.
- Relevance: an error-propagation diagnosis (C6). Pass@k with k > 1 hides selection difficulty.

**VeriMoA: A Mixture-of-Agents Framework for Spec-to-HDL Generation** — H. Ping et al., arXiv 2510.27617 (2025) [V-arXiv].
- Method: mixture-of-agents (MoA) layers with **quality-guided caching** of every intermediate HDL output (rank and select across layers), plus multi-path generation through C++ and Python intermediates.
- Data: VerilogEval 2.0, RTLLM 2.0. Results: +15-30% Pass@1 across backbones.
- Relevance: keep-best archive against noise propagation (C6).

**ChipMATE: Multi-Agent Training via RL for Enhanced RTL Generation** — Z. Yu et al., arXiv 2605.12857 (2026) [V-arXiv].
- Problem: agentic RTL systems assume a golden testbench at generation time.
- Method:
  - A Verilog agent and a Python reference-model agent *mutually verify* each other on random stimuli, with no golden oracle.
  - Backtracking to stop error propagation.
  - Joint RL training on 64.4K reference-model samples.
- Results: 75.0/80.1% pass@1 on VerilogEval v2 (4B/9B).
- Relevance: an independent-redundancy verifier when no oracle exists (C10, C6).
- Code: https://github.com/zhongkaiyu/ChipMATE

**SeqFeed: Improving Agentic RTL Code Generation with Sequential Behavior Feedback** — Y. Du et al., arXiv 2608.16934 (2026) [V-arXiv].
- Method: SeQuery, an SQL-like waveform query language, plus SeGraph, a cross-cycle dependency graph. Together they make feedback event-addressable, dependency-traceable and iteratively queryable.
- Results: pass-rate gains across LLMs; the two parts are complementary.
- Relevance: C5, the design of feedback representation.

**Veri-Sure: Contract-Aware Multi-Agent Framework with Temporal Tracing and Formal Verification** — J. Liu et al., arXiv 2601.19747 (2026) [V-arXiv].
- Problems named: limited simulation coverage, **repair hallucinations and regressions in iterative debugging**, and **semantic drift across agent hand-offs**.
- Method: a design contract shared by agents; localized patches through static dependency slicing; formal checks (assertions plus Boolean equivalence).
- Data: VerilogEval-v2-EXT (+53 industrial tasks).

**ChipCraftBrain: Validation-First RTL Generation via Multi-Agent Orchestration** — C. Eryilmaz, arXiv 2604.19856 (2026) [V-arXiv].
- Method:
  - PPO orchestrator over 6 agents.
  - **Symbolic solvers for K-map and truth-table problems**.
  - 321-pattern knowledge base plus 971 reference implementations.
- Results:
  - 97.2% mean pass@1 on VerilogEval-Human, compared with ChipAgents 97.4% (self-reported) and MAGE 95.9%.
  - CVDP non-agentic subset: 94.7%.
- Relevance: symbolic components take over where they are exact.

**Open-Source LLM-Driven Formal Verification: A Multi-Agent Pipeline for RTL Repair** — H. T. Tran, arXiv 2607.28877 (2026) [V-arXiv].
- Method: counterexample-guided repair with Yosys, SymbiYosys and Z3.
- Results: **only 1/6 benchmarks repaired reliably**. Four failure modes: bounded-cover vacuity, spec ambiguity, temporal-logic bugs, multi-property pressure.
- Relevance: even sound verifiers fail when the *specification* fed to the verifier is LLM-written.

**ChipAgents (company)**: no peer-reviewed or arXiv paper found. DVCon 2025 tutorial slides claim 97-99% on VerilogEval. Treat as UNVERIFIED vendor claims.

**RL with verifiable rewards (training-time use of the verifier), brief:**
- **QiMeng-CodeV-R1** (Y. Zhu et al., NeurIPS 2025 [V]):
  - Rule-based testbench equivalence checking against golden references.
  - Round-trip NL-code-NL data filtering.
  - Distill-then-RL with adaptive DAPO.
  - 68.6%/72.9% pass@1 on VerilogEval v2 and RTLLM v1.1. Code: https://github.com/iprc-dip/CodeV-R1.
- **VeriReason** (Y. Wang et al., GLSVLSI 2026 [V]): SFT plus GRPO with testbench rewards and structural heuristics. 83.1% on VerilogEval-Machine.
- Relevance: verifiable rewards are the training-time analogue of C1. Not needed for ANCHOR's bounded round.

### 3.2 EDA and analog: experience and skill accumulation

**MechMem-RTL: Reusing Verified Mechanism Memories for LLM-Based RTL Repair** — M. Cheng et al., arXiv 2607.17053 (2026) [V-arXiv]. **The most directly applicable memory design.**
- Problem: similarity RAG over task text misguides repair because text poorly reflects cycle-level semantics.
- Method:
  - Each record links trigger evidence, a diagnosed failure mechanism, a local repair action, preservation constraints and a verification summary.
  - A record is injected **only when the deterministic verifier evidence strictly matches the stored trigger**. Otherwise only current evidence is used.
- Data: 48 sequential RTL tasks × 6 repair models, at most 2 attempts.
- Results: 180/288 pairs solved, vs 109 for standard feedback repair and 107 for task-similarity RAG.
- Relevance: C7. Key memory by structural/verifier evidence, not text.

**Verilog-Evolve: Feedback-Driven and Skill-Evolving Verilog Generation** — Z. Pei, ..., B. Yu, arXiv 2605.26498 (2026) [V-arXiv].
- Method:
  - Per task: diverse minor candidates evaluated by simulation, Yosys synthesis, an ABC timing proxy and optional GEMM metrics. The best is promoted into a major version.
  - Across tasks: a modular skill library with create/improve/skip decisions driven by verifier reports. "Validation-gated skill evolution".
- Results: better functional success and promotion stability. Gated evolution gives the best downstream score and the best GEMM held-out pass rate.

**VeriAgent: Tool-Integrated Multi-Agent System with Evolving Memory for PPA-Aware RTL** — Y. Wang et al., arXiv 2603.17613 (2026) [V-arXiv].
- Method: Programmer, Correctness and PPA agents in an EDA-tool loop. An "Evolved Memory Mechanism" stores optimization experience as structured nodes managed by a memory manager.
- Results: qualitative PPA gains in the abstract.

**Dr. RTL: Autonomous Agentic RTL Optimization through Tool-Grounded Self-Improvement** — W. Fang, ..., Z. Xie, arXiv 2604.14989 (2026) [V-arXiv].
- Method: critical-path analysis, parallel RTL rewrites and an industrial tool flow. **Group-relative skill learning** compares parallel rewrites and distills them into an interpretable 47-entry pattern-strategy library.
- Data: 20 real designs.
- Results: WNS/TNS +21%/+17% and area -6% vs the leading commercial synthesis tool.
- Relevance: experience distilled from *contrasts* evaluated by a sound tool (C7).

**AnalogCoder** (AAAI 2025 [V]) and **AnalogCoder-Pro** (IEEE TCAD 2026 [V]) — Y. Lai et al. Full notes in Topic B. Mechanism details from the code (§4):
- The feedback flow is deterministic: PySpice execution errors, an operating-point check of MOSFET regions, and per-type function-check scripts.
- The "circuit tool library" holds subcircuits archived only after they passed these checks. Each is annotated with **measured** specs (gain, phase, bias voltage) and offered to the LLM as a table for retrieval.
- Pro adds waveform-image feedback and Bayesian-optimization sizing.

**AnalogAgent: Self-Improving Analog Circuit Design Automation with LLM Agents** — Z. Bao et al., KDD 2026 [V]. Full notes in Topic B.
- Mechanism: Code Generator, Design Optimizer and Knowledge Curator distill **execution feedback** into an ACE-style playbook (self-evolving memory).
- Results: 92% Pass@1 (Gemini), 97.4% (GPT-5); Qwen-8B +48.8% average.
- Relevance: a positive memory result where the feedback is simulator-grounded.

**Long-Horizon Analog Design Bench** — Analog Design Bench Team, arXiv 2609.33356 (2026) [V-arXiv].
- Setup: 50 transistor-level tasks from 17 designers. An isolated verifier runs specification tests. 15 agent configurations × 2,250 two-hour attempts.
- Results:
  - Full-spec pass rates range from 8% to 78%.
  - Electrical closure is the dominant failure.
  - **General skill documents give little benefit and sometimes reduce performance.**
  - A task-matched reference topology adds +18.7 pp for DeepSeek V4 Pro.
- Relevance: the strongest negative control for "expert-knowledge documents" (C7). Specific retrieved exemplars beat generic knowledge.

**EXPLORE: Exploration with Guided Search for Analog Topology Generation using Language Models** — G. Zhou et al., MLCAD 2026 (accepted per arXiv comment) [V].
- Method: simulator-guided MCTS over transformer decoding. High-confidence structural tokens are bypassed, so simulator budget goes to topology-altering decisions.
- Results: success 12% one-shot, 33% sampling-and-filter, **65% EXPLORE at the same search budget**. MSE more than 20% lower.
- Relevance: an LM prior shows value as budget efficiency inside search (C8).

### 3.3 Schematic- and diagram-specific EDA items (mechanism notes; full entries in Topic B and the idea-stage survey)

- **EEschematic** (arXiv 2510.17002) [V-arXiv], from the local clone `E:\DAC_ANCHOR\refs\EEschematic`:
  - The "check" step is an LLM self-check prompt asking whether the schema matches the netlist (VDD/GND present, source count, overlaps under 5 grid units). It is not a deterministic verifier.
  - `modify_prompt.txt` revises placement from screenshots, so it is a VLM critic.
  - Overlap information for wire correction is computed in code, and wiring is algorithmic.
  - Its correctness loop is therefore LLM-intrinsic (C1), unlike ANCHOR's saved-file verifier.
- **CircuitLM** (ICLAD 2026 [V]; https://github.com/Khandakar227/CircuitLM): a five-stage multi-agent pipeline to CircuitJSON grounded in a component and pinout knowledge base. Its evaluation is two-layer: a deterministic ERC engine with severities, plus an LLM-as-judge meta-evaluator. 100 prompts × 5 LLMs.
- **MultModLM** (arXiv 2606.27666) [V-arXiv]: RTL → schematic benchmark of 99 modules with rubric, self-, cross-, blind and human evaluation. **LLM evaluators show near-zero agreement with human raters.** The authors conclude that LLM-as-judge is unreliable in structurally precise domains and call for structural and formal checkers.

### 3.4 Self-correction and critique (general)

- **Self-Refine** — A. Madaan et al., NeurIPS 2023 [V].
  - Method: one LLM acts as generator, feedback provider and refiner, iterated.
  - Data: 7 tasks.
  - Results: about +20% absolute on average, preferred by humans and automatic metrics.
  - Limitation (recalled): the gains concentrate on preference-like tasks and are small on math reasoning. Later work attributes this to self-bias.
  - Code: https://github.com/madaan/self-refine
- **Reflexion** — N. Shinn et al., NeurIPS 2023 [V].
  - Method: verbal reflections on task feedback are stored in an episodic memory.
  - Results: 91% pass@1 on HumanEval vs 80% for GPT-4.
  - Limitation (recalled): the programming feedback comes from self-generated unit tests, an imperfect verifier (C3).
  - Code: https://github.com/noahshinn/reflexion
- **CRITIC: LLMs Can Self-Correct with Tool-Interactive Critiquing** — Z. Gou et al., ICLR 2024 [V].
  - Method: critique through tools (search engine, code interpreter, toxicity API), then revise.
  - Tasks: QA, math program synthesis, detoxification.
  - Finding: external feedback is "crucial".
  - Code: https://github.com/microsoft/ProphetNet (CRITIC subproject).
- **Teaching LLMs to Self-Debug** — X. Chen et al., ICLR 2024 [V].
  - Method: rubber-duck explanation plus execution results.
  - Results: +2-3% on Spider without unit tests; up to +12% with unit tests (TransCoder, MBPP). Matches baselines that sample 10× more programs.
  - Note: the gain is larger when an executable verifier exists.
- **Large Language Models Cannot Self-Correct Reasoning Yet** — J. Huang et al., ICLR 2024 [V]. Intrinsic self-correction does not improve reasoning and sometimes degrades it. Earlier positive reports used oracle labels to decide when to stop.
- **Is Self-Repair a Silver Bullet for Code Generation?** — T. X. Olausson et al., ICLR 2024 [V].
  - Data: HumanEval and APPS with Code Llama, GPT-3.5 and GPT-4.
  - Results: gains are modest once cost is counted. The bottleneck is feedback quality: feedback from a stronger model or from humans gives much larger gains.
  - Code: https://github.com/theoxo/self-repair
- **When Can LLMs Actually Correct Their Own Mistakes? A Critical Survey** — R. Kamoi et al., TACL 2024 [V].
  - No success with prompted-LLM feedback except in specially suited tasks. Self-correction works with reliable external feedback, or after large-scale fine-tuning.
  - Provides an experimental-design checklist. Use it for ANCHOR's ablation design.
- **Can LLMs Really Improve by Self-critiquing Their Own Plans?** — K. Valmeekam et al., arXiv 2310.08118 (2023) [V-arXiv].
  - Setting: GPT-4 as both planner and verifier on a planning domain (Blocksworld, recalled).
  - Results: self-critique *lowers* performance compared with a sound verifier. The LLM verifier gives many false positives. Binary vs detailed feedback barely matters.
- **GPT-4 Doesn't Know It's Wrong** — K. Stechly et al., arXiv 2310.12397 (2023) [V-arXiv]: graph coloring. A precursor of the next entry.
- **On the Self-Verification Limitations of LLMs on Reasoning and Planning Tasks** — K. Stechly, K. Valmeekam, S. Kambhampati, ICLR 2025 [V].
  - Tasks: Game of 24, graph coloring, STRIPS.
  - Results: performance collapses under self-critique and gains significantly with a sound external verifier. **Merely re-prompting with a sound verifier keeps most of the benefit.**
- **SELF-[IN]CORRECT: LLMs Struggle with Discriminating Self-Generated Responses** — D. Jiang et al., AAAI 2025 [V]. Models are not reliably better at discriminating among their own alternatives than at generating them.
- **Pride and Prejudice: LLM Amplifies Self-Bias in Self-Refinement** — W. Xu et al., ACL 2024 [V].
  - Self-bias appears in all 6 LLMs tested. Self-refine improves fluency but amplifies bias. Larger models and **accurate external feedback** reduce it.
  - Code: https://github.com/xu1998hz/llm_self_bias
- **Small Language Models Need Strong Verifiers to Self-Correct Reasoning** — Y. Zhang et al., Findings of ACL 2024 [V]. Self-correction gains appear with a strong GPT-4 verifier. A weak self-verifier fails at deciding *when* to correct.
- **Mind the Gap: Examining the Self-Improvement Capabilities of LLMs** — Y. Song et al., ICLR 2025 [V]. Self-improvement is governed by the **generation-verification gap**, which scales with pretraining compute. This is the formal statement of C1: a loop helps only where verifying is easier than generating.
- **Generative Verifiers (GenRM)** — L. Zhang et al., ICLR 2025 [V].
  - Method: a verifier trained by next-token prediction.
  - Results: best-of-N gains of 5 → 45.3% on algorithmic tasks and 73 → 93.4% on GSM8K.
  - Note: a *trained* verifier can beat prompted LLM-as-judge. That would require labeled data, which ANCHOR does not have at scale.

### 3.5 Multi-agent debate and collaboration

- **Improving Factuality and Reasoning through Multiagent Debate** — Y. Du et al., ICML 2024 (PMLR 235) [V]. Multiple instances propose and critique over rounds, with gains on math, strategy and factuality. Code: https://github.com/composable-models/llm_multiagent_debate
- **Encouraging Divergent Thinking through Multi-Agent Debate (MAD)** — T. Liang et al., EMNLP 2024 [V]. Addresses "degeneration-of-thought" in self-reflection through debaters and a judge. Code: https://github.com/Skytliang/Multi-Agents-Debate
- **Should we be going MAD?** — A. Smit et al., ICML 2024 [V].
  - Results: MAD does not reliably beat self-consistency or ensembling. It is hyperparameter-sensitive: tuning agreement intensity moves Multi-Persona from worst to best.
  - Code: https://github.com/instadeepai/DebateLLM
- **Rethinking the Bounds of LLM Reasoning: Are Multi-Agent Discussions the Key?** — Q. Wang et al., ACL 2024 [V]. A single agent with a strong prompt roughly matches the best discussion. Discussion wins only when there are no demonstrations.
- **Debate or Vote** — H. K. Choi, X. Zhu, S. Li, NeurIPS 2025 (spotlight) [V].
  - Majority voting explains most MAD gains across 7 benchmarks. Debate induces a martingale over beliefs, so on its own it does not raise expected correctness.
  - Interventions that bias updates toward correction help.
  - Code: https://github.com/deeplearning-wisc/debate-or-vote
- **Stop Overvaluing Multi-Agent Debate** — H. Zhang et al., arXiv 2502.08788 (2025, position) [V-arXiv]. 5 MAD methods × 9 benchmarks × 4 models: MAD often fails to beat CoT/SC even with more compute. **Model heterogeneity** improves it consistently.
- **Why Do Multi-Agent LLM Systems Fail? (MAST)** — M. Cemri et al., NeurIPS 2025 [V].
  - Data: 1600+ traces from 7 frameworks.
  - Taxonomy: 14 failure modes in 3 categories (system design, inter-agent misalignment, task verification), with inter-annotator kappa 0.88.
  - MAS gains are "often minimal".
  - Code: https://github.com/multi-agent-systems-failure-taxonomy/MAST
- **More Agents Is All You Need** — J. Li et al., TMLR 2024 [V]. Plain sampling-and-voting scales with the number of agents, more on harder tasks. This is the baseline any "multi-agent" method must beat. Code: https://github.com/MoreAgentsIsAllYouNeed/AgentForest
- **Are More LLM Calls All You Need?** — L. Chen et al., NeurIPS 2024 [V]. Vote and Filter-Vote performance can rise and then fall with the number of calls, because easy and hard queries mix. The optimal number of calls can be predicted.

### 3.6 LLM- and MLLM-as-judge reliability

- **Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena** — L. Zheng et al., NeurIPS 2023 Datasets and Benchmarks [V].
  - GPT-4 reaches over 80% agreement with humans, similar to human-human agreement (recalled).
  - Position, verbosity and self-enhancement biases are documented (recalled).
  - Code: https://github.com/lm-sys/FastChat (llm_judge).
- **Large Language Models are not Fair Evaluators** — P. Wang et al., ACL 2024 [V]. Strong position bias: swapping the answer order flips verdicts. Mitigations: multiple-evidence calibration, balanced positions, human in the loop.
- **LLM Evaluators Recognize and Favor Their Own Generations** — A. Panickssery, S. R. Bowman, S. Feng, NeurIPS 2024 [V]. Self-recognition correlates linearly with self-preference (C4).
- **JudgeBench** — S. Tan et al., ICLR 2025 [V]. On objectively labeled hard pairs, strong judges such as GPT-4o are "slightly better than random". Code: https://github.com/ScalerLab/JudgeBench
- **Justice or Prejudice? Quantifying Biases in LLM-as-a-Judge (CALM)** — J. Ye et al., arXiv 2410.02736 (2024) [V-arXiv; ICLR 2025 venue not confirmed here]. 12 bias types quantified.
- **LLMs instead of Human Judges? (JUDGE-BENCH, 20 datasets)** — A. Bavaresco et al., ACL 2025 [V]. Reliability varies with the property, the expertise of the human judges and the data source. Validate against humans before use.
- **MLLM-as-a-Judge** — D. Chen et al., ICML 2024 (oral) [V]. MLLM judges are human-like on **pair comparison** and diverge on scoring and batch ranking. Bias, hallucination and inconsistency are documented. **Use pairwise.**
- **MultModLM** (§3.3): near-zero agreement on hardware schematics.

### 3.7 Verifiers, resampling and LLMs inside search

- **Large Language Monkeys: Scaling Inference Compute with Repeated Sampling** — B. Brown et al., arXiv 2407.21787 (2024) [V-arXiv].
  - Coverage scales log-linearly with samples. SWE-bench Lite rises from 15.9% to 56% with 250 samples.
  - Without automatic verifiers, voting and reward models plateau beyond a few hundred samples.
- **The Limits of Inference Scaling Through Resampling** — B. Stroebl, S. Kapoor, A. Narayanan, arXiv 2411.17501 (2024) [V-arXiv].
  - Verifiers with false positives cap resampling accuracy at any budget. A model's false-positive rate correlates with its single-sample accuracy.
  - The optimal number of attempts is often under 10.
  - False positives also show poorer adherence to style conventions. Relevant to "verified but unconventional drawings".
- **LLMs Can't Plan, But Can Help Planning in LLM-Modulo Frameworks** — S. Kambhampati et al., ICML 2024 [V]. Position paper: LLMs act as approximate knowledge sources and idea generators inside a loop with **sound external verifiers or critics**, which may themselves be acquired with LLM help. ANCHOR's architecture is an instance of this.
- **FunSearch: Mathematical discoveries from program search with LLMs** — B. Romera-Paredes et al., Nature 2024 [V] (DOI 10.1038/s41586-023-06924-6). The LLM mutates programs inside an evaluator-driven evolutionary loop. Code: https://github.com/google-deepmind/funsearch
- **AlphaEvolve** — A. Novikov et al., arXiv 2506.13131 (2025 white paper) [V-arXiv]. An evolutionary coding agent with evaluators. Reports a 4×4 complex matrix multiplication with 48 scalar multiplications and an "equivalent simplification in the circuit design of hardware accelerators".
- **Evolution of Heuristics (EoH)** — F. Liu et al., ICML 2024 [V]. Co-evolves thoughts and code and beats FunSearch on combinatorial-optimization benchmarks. Code: https://github.com/FeiLiu36/EoH
- **ReEvo** — H. Ye et al., NeurIPS 2024 [V]. Evolution plus LLM "reflections" as verbal gradients. Code: https://github.com/ai4co/reevo
- **Understanding the Importance of Evolutionary Search in Automated Heuristic Design with LLMs** — R. Zhang et al., PPSN 2024 [V].
  - Proposes a simple (1+1)-EPS baseline. Benchmark: 4 methods × 4 problems × 9 LLMs × 5 runs.
  - Takeaways (paper p. 3): "the inherent generative capability of LLMs alone is insufficient", and the performance of existing methods "varies significantly". Prior evaluations used inadequate baselines.
  - Code: https://github.com/zhichao-lu/llm-eps
- **Greedy Is a Strong Default: Agents as Iterative Optimizers** — Y. Li, arXiv 2603.27415 (2026) [V-arXiv]. With an LLM proposer, simulated annealing, parallel investigators and a second LLM give no benefit over greedy hill climbing at 2-3× the evaluations. Round 1 delivers most of the gain.
- **FrontierCO** — S. Feng et al., ICLR 2026 [V]. 16 ML solvers, including LLM agents (FunSearch, Self-Refine, ReEvo), vs classical solvers on real-world-scale CO. A persistent gap remains and widens with size.

### 3.8 Experience and skill memory (general)

- **Voyager** — G. Wang et al., arXiv 2305.16291 (2023) [V-arXiv; TMLR publication UNVERIFIED here].
  - Method: automatic curriculum; a skill library of *executable code*; iterative prompting with environment feedback, execution errors and **self-verification** (a GPT-4 critic checks task success before a skill is stored).
  - Results: 3.3× more items and tech-tree milestones up to 15.3× faster.
  - The ablation shows every component matters. A "self-verification most important, ~73%" figure is recalled and UNVERIFIED.
  - Code: https://github.com/MineDojo/Voyager
- **ExpeL: LLM Agents Are Experiential Learners** — A. Zhao et al., AAAI 2024 [V]. Extracts natural-language insights by comparing successes and failures on training tasks and recalls insights and trajectories at inference. Rewards come from the environment. Code: https://github.com/LeapLabTHU/ExpeL
- **Agent Workflow Memory** — Z. Z. Wang et al., ICML 2025 [V].
  - Method: induces reusable workflows from trajectories that an **LM evaluator** judges successful (online) or from ground-truth training examples (offline).
  - Results: +24.6% and +51.1% relative success on Mind2Web and WebArena.
  - Code: https://github.com/zorazrw/agent-workflow-memory
- **Buffer of Thoughts** — L. Yang et al., NeurIPS 2024 [V]. A meta-buffer of thought-templates with a buffer manager. +11% Game of 24, +20% Geometric Shapes, +51% Checkmate-in-One, at 12% of the cost of ToT/GoT. Code: https://github.com/YangLing0818/buffer-of-thought-llm
- **Dynamic Cheatsheet** — M. Suzgun et al., EACL 2026 [V].
  - Self-curated test-time memory.
  - Results: Game of 24 rises from 10% to 99% once a *validated Python solver* is stored. AIME doubles for Claude 3.5.
  - Note: the largest gains come when the memory stores executable, self-checking artifacts.
  - Code: https://github.com/suzgunmirac/dynamic-cheatsheet
- **ReasoningBank** — S. Ouyang et al., ICLR 2026 [V]. Distills strategies from *self-judged* successes and failures and beats raw-trajectory and success-only memories. Memory-aware test-time scaling uses contrastive signals. Code: https://github.com/google-research/reasoning-bank
- **Agentic Context Engineering (ACE)** — Q. Zhang et al., ICLR 2026 [V].
  - Method: evolving "playbooks" through generation, reflection and curation, with incremental structured updates against "brevity bias" and "context collapse".
  - Results: +10.6% on agents, +8.6% on finance. Works from execution feedback without labels.
  - Code: https://github.com/ace-agent/ace

### 3.9 VLM critics and render-in-the-loop for charts, diagrams, TikZ and SVG

- **ChartMimic** — C. Yang et al., ICLR 2025 [V]. 4,800 chart-to-code triplets with multi-level automatic metrics on code and rendering. GPT-4o averages 82.2. Code: https://github.com/ChartMimic/ChartMimic
- **Plot2Code** — C. Wu et al., Findings of NAACL 2025 [V]. 132 matplotlib plots. Metrics: pass rate, text-match ratio and a GPT-4V overall rating reported as consistent with humans. Data: HF TencentARC/Plot2Code.
- **METAL: A Multi-Agent Framework for Chart Generation with Test-Time Scaling** — B. Li et al., ACL 2025 [V].
  - Method: generation, visual-critique, code-critique and revision agents.
  - Results: +5.2% over the best prior. Performance rises monotonically with log token budget (512 → 8192).
  - Finding: **separating modalities in critique** (visual critic vs code critic) improves VLM self-correction.
- **VISCO** — X. Wu et al., CVPR 2025 [V].
  - Setup: dense step-level critique and correction benchmark covering 24 LVLMs.
  - Results: human critiques help a lot, while **model critiques are less helpful and sometimes harmful**.
  - Failure modes: failing to critique perception, reluctance to "say no", exaggerated error propagation.
  - LookBack (re-checking the image per claim) adds up to +13.5%.
- **DiagramAgent / DiagramGenBenchmark** — J. Wei et al., CVPR 2025 [V]. Plan, Code, Check and Diagram-to-Code agents across 8 diagram types, evaluated with objective metrics plus a human study.
- **See it. Say it. Sorted.** — H. Zhang, J. Liu, E. Li, arXiv 2508.15222 (2025) [V-arXiv].
  - Method: a Critic VLM proposes *qualitative, relational* edits; several LLMs produce SVG updates with conservative-to-aggressive strategies; a Judge VLM selects the best ("ensuring stable improvement").
  - Evaluation: only 10 sketches.
  - Relevance: the pattern "VLM proposes qualitative relations, a program applies exact geometry" matches ANCHOR's division of labor.
  - Code: https://github.com/hantaoZhangrichard/see_it_say_it_sorted
- **IntroSVG** — F. Wang et al., arXiv 2603.09312 (2026) [V-arXiv]. One VLM acts as both generator and critic on rendered PNGs, trained by SFT plus DPO with a teacher-built preference set. It works because the critic is *trained*, not prompted.
- **RLRF: Rendering-Aware RL for Vector Graphics** — J. A. Rodriguez et al., NeurIPS 2025 [V]. The reward is the rendered SVG compared with the target image.
- **IR4RL: RL from Intermediate Renders for Image-to-Code** — O. Kaduri et al., arXiv 2609.34587 (2026) [V-arXiv]. Uses dense token-level render-progress rewards for SVG and TikZ.
- **vTikZ: LLM Code Customization with Visual Results** — C. Reux et al., EASE 2025 [V]. A benchmark plus a visual-feedback reviewing tool. LLMs struggle to edit code in line with visual intent.
- **Imperfect Visual Verification for Code Edition: A Case Study on TikZ** — C. Reux et al., arXiv 2606.15693 (2026) [V-arXiv]. **The closest analogue to an ANCHOR VLM reviewer.**
  - Setup: no deterministic verifier exists, so it studies refinement with *imperfect* LLM and tool-augmented visual verifiers.
  - Results:
    - Verifier F1 reaches at most 0.815.
    - Feedback adds 11-20 perfect customizations for Qwen3-VL-30B but only +5 for Gemini-3. Strong models benefit more from accurate verification that prevents premature acceptance.
    - Feedback works only when it is precise, actionable, complete and grounded in the instruction.
- **VisCoder** — Y. Ni et al., Findings of EMNLP 2025 [V]. VisCode-200K includes 45K multi-turn correction dialogues driven by runtime feedback, and the paper uses a self-debug evaluation protocol.
- **AutoFigure** — M. Zhu et al., ICLR 2026 [V]. FigureBench has 3,300 text-figure pairs; the system "thinks, recombines and validates" before rendering. Code: https://github.com/ResearAI/AutoFigure
- **PaperBanana** — D. Zhu et al., arXiv 2601.23265 (2026) [V-arXiv]. Retrieve, plan, render and self-critique agents. PaperBananaBench has 292 NeurIPS'25 methodology diagrams.
- **PaperBanana-Interact** — X. Wu et al., arXiv 2608.30241 (2026) [V-arXiv].
  - Setup: multi-turn refinement on 292 images and 3,518 requirements.
  - Problem: baseline systems show **quality drift** (quality declines over turns) and **forgetting**.
  - Fix: an internal critique-and-refine loop gives +11.9-18.6 quality points and 3.7-6.2 points less forgetting.
- **SciFig** — S. Huang et al., arXiv 2601.04390 (2026) [V-arXiv]. Planning, layout synthesis, component rendering and iterative refinement produce **editable XML** figures. SciFig-Bench has 435 author-drawn figures.
- **Crafter** — H. Zhao et al., arXiv 2605.30611 (2026) [V-arXiv]. Argues that localized errors on structured compositions need "not a stronger backbone but a harness". Code: https://github.com/HaozheZhao/Crafter
- **Visual Sketchpad** — Y. Hu et al., NeurIPS 2024 [V]. MLLMs draw auxiliary marks with tools and vision specialists, gaining +12.7% on math and +8.6% on vision tasks. Relevant if a VLM must inspect drawings: give it tool-drawn overlays such as highlighted nets, instead of asking it to count.

### 3.10 Research harness

- **ARIS: Autonomous Research via Adversarial Multi-Agent Collaboration** — R. Yang, Y. Li, S. Li, arXiv 2605.03042 (2026) [V-arXiv]; https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep (local clone `E:\DAC_ANCHOR\refs\ARIS`).
  - Design: an executor plus a reviewer from a **different model family** by default.
  - Named failure mode: "plausible unsupported success".
  - Assurance layer: integrity verification, result-to-claim mapping and claim audit.
  - Relevant both to how round 4 itself is run and as support for C4.

---

## 4. Implementation notes from repositories (read in this session)

- **MAGE** (`src/mage/agent.py`, `sim_judge.py`, `tb_generator.py`; repo HEAD fetched 2026-10-18):
  - `rtl_max_candidates = 20` and `rtl_selected_candidates = 2`. Candidates are sorted by `sim_mismatch_cnt` and de-duplicated by mismatch count. The first passing candidate wins.
  - `SimJudge` is an LLM that decides `tb_needs_fix`, with a forced rule on testbench syntax errors.
  - In `tb_generator.py`, `GOLDEN_TB_PROMPT` tells the model to *improve the given golden testbench* and "ALWAYS FOLLOW the golden testbench" over the spec. The README example config sets `use_golden_tb_in_mage: True`.
  - Conclusion: the external signal in the loop includes the benchmark's reference testbench (C10).
- **VerilogCoder:** bundles a modified AutoGen. The inputs are the spec **and a testbench**. Prompts are tuned for GPT-4 and Llama3.
- **AnalogCoder** (`gpt_run.py`, `lib_info.tsv`, `problem_check/*.py`):
  - The loop applies, in order: execution-error capture (PySpice/ngspice), `check_netlist` (I/O node presence plus operating-point MOSFET-region warnings), and `check_function` (per-type scripts such as Opamp.py and Inverter.py).
  - `lib_info.tsv` stores 15 archived subcircuits with *measured* Av, common-mode Av, input phase and bias voltage. These are injected into the prompt as `[SUBCIRCUITS_INFO]` and `[CALL_INFO]`.
  - The memory therefore holds verified artifacts plus measured interface specs, not prose.
- **EEschematic** (local clone): see §3.3. LLM self-check prompts (`check_prompt.txt`), screenshot-driven modification (`modify_prompt.txt`), code-computed overlaps and algorithmic wiring.
- **ChipMATE:** the README states that a Verilog agent and a Python reference-model agent cross-verify on random stimuli with no golden testbench.

---

## 5. Open items and UNVERIFIED

- Venues not confirmed:
  - VeriAssist (2406.00115)
  - AIvril (2409.11411)
  - CoopetitiveV (2412.11014)
  - CALM (2410.02736; possibly ICLR 2025)
  - Voyager (possibly TMLR 2024)
  - Large Language Monkeys (2407.21787)
  - Stroebl et al. (2411.17501)
  - Valmeekam (2310.08118) and Stechly (2310.12397), probably NeurIPS'23 workshop papers
- Recalled, not re-read: the Voyager "self-verification ≈ -73%" ablation figure, Reflexion's use of self-generated tests, Self-Refine's small math gains, and MT-Bench's ">80% agreement".
- ChipAgents: vendor slides only. No paper found.
- The FunSearch BibTeX entry has an abbreviated author list. Complete it from the DOI before citing.
- No study was found that measures LLM- or VLM-judge reliability specifically for **analog schematic readability** (MultModLM covers digital RTL → schematic). This is a gap ANCHOR could fill with its human study plus judge calibration.
- No paper was found that ablates a Designer-Reviewer loop on a **solver-based** diagram or layout generator against budget-matched solver search. This is the experiment ANCHOR would contribute.

---

## 6. BibTeX (verified entries)

Generated from arXiv API metadata (full author lists). Venues are as verified above; `@misc` marks preprints or unconfirmed venues.

```bibtex
@inproceedings{shinn2023reflexion,
  title     = {{Reflexion: Language Agents with Verbal Reinforcement Learning}},
  author    = {Noah Shinn and Federico Cassano and Edward Berman and Ashwin Gopinath and Karthik Narasimhan and Shunyu Yao},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2023},
  eprint    = {2303.11366},
  archivePrefix = {arXiv}
}

@inproceedings{madaan2023selfrefine,
  title     = {{Self-Refine: Iterative Refinement with Self-Feedback}},
  author    = {Aman Madaan and Niket Tandon and Prakhar Gupta and Skyler Hallinan and Luyu Gao and Sarah Wiegreffe and Uri Alon and Nouha Dziri and Shrimai Prabhumoye and Yiming Yang and Shashank Gupta and Bodhisattwa Prasad Majumder and Katherine Hermann and Sean Welleck and Amir Yazdanbakhsh and Peter Clark},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2023},
  eprint    = {2303.17651},
  archivePrefix = {arXiv}
}

@inproceedings{gou2024critic,
  title     = {{CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing}},
  author    = {Zhibin Gou and Zhihong Shao and Yeyun Gong and Yelong Shen and Yujiu Yang and Nan Duan and Weizhu Chen},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2024},
  eprint    = {2305.11738},
  archivePrefix = {arXiv}
}

@inproceedings{chen2024selfdebug,
  title     = {{Teaching Large Language Models to Self-Debug}},
  author    = {Xinyun Chen and Maxwell Lin and Nathanael Schärli and Denny Zhou},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2024},
  eprint    = {2304.05128},
  archivePrefix = {arXiv}
}

@inproceedings{huang2024cannot,
  title     = {{Large Language Models Cannot Self-Correct Reasoning Yet}},
  author    = {Jie Huang and Xinyun Chen and Swaroop Mishra and Huaixiu Steven Zheng and Adams Wei Yu and Xinying Song and Denny Zhou},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2024},
  eprint    = {2310.01798},
  archivePrefix = {arXiv}
}

@inproceedings{olausson2024selfrepair,
  title     = {{Is Self-Repair a Silver Bullet for Code Generation?}},
  author    = {Theo X. Olausson and Jeevana Priya Inala and Chenglong Wang and Jianfeng Gao and Armando Solar-Lezama},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2024},
  eprint    = {2306.09896},
  archivePrefix = {arXiv}
}

@article{kamoi2024selfcorrection,
  title   = {{When Can LLMs Actually Correct Their Own Mistakes? A Critical Survey of Self-Correction of LLMs}},
  author  = {Ryo Kamoi and Yusen Zhang and Nan Zhang and Jiawei Han and Rui Zhang},
  journal = {Transactions of the Association for Computational Linguistics},
  year    = {2024},
  eprint  = {2406.01297},
  archivePrefix = {arXiv}
}

@misc{valmeekam2023selfcritique,
  title  = {{Can Large Language Models Really Improve by Self-critiquing Their Own Plans?}},
  author = {Karthik Valmeekam and Matthew Marquez and Subbarao Kambhampati},
  year   = {2023},
  eprint = {2310.08118},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2310.08118}
}

@misc{stechly2023gpt4wrong,
  title  = {{GPT-4 Doesn't Know It's Wrong: An Analysis of Iterative Prompting for Reasoning Problems}},
  author = {Kaya Stechly and Matthew Marquez and Subbarao Kambhampati},
  year   = {2023},
  eprint = {2310.12397},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2310.12397}
}

@inproceedings{stechly2025selfverification,
  title     = {{On the Self-Verification Limitations of Large Language Models on Reasoning and Planning Tasks}},
  author    = {Kaya Stechly and Karthik Valmeekam and Subbarao Kambhampati},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2025},
  eprint    = {2402.08115},
  archivePrefix = {arXiv}
}

@inproceedings{kambhampati2024llmmodulo,
  title     = {{LLMs Can't Plan, But Can Help Planning in LLM-Modulo Frameworks}},
  author    = {Subbarao Kambhampati and Karthik Valmeekam and Lin Guan and Mudit Verma and Kaya Stechly and Siddhant Bhambri and Lucas Saldyt and Anil Murthy},
  booktitle = {International Conference on Machine Learning (ICML), PMLR 235},
  year      = {2024},
  eprint    = {2402.01817},
  archivePrefix = {arXiv}
}

@inproceedings{jiang2025selfincorrect,
  title     = {{SELF-[IN]CORRECT: LLMs Struggle with Discriminating Self-Generated Responses}},
  author    = {Dongwei Jiang and Jingyu Zhang and Orion Weller and Nathaniel Weir and Benjamin Van Durme and Daniel Khashabi},
  booktitle = {AAAI Conference on Artificial Intelligence},
  year      = {2025},
  eprint    = {2404.04298},
  archivePrefix = {arXiv}
}

@inproceedings{xu2024pride,
  title     = {{Pride and Prejudice: LLM Amplifies Self-Bias in Self-Refinement}},
  author    = {Wenda Xu and Guanglei Zhu and Xuandong Zhao and Liangming Pan and Lei Li and William Yang Wang},
  booktitle = {Annual Meeting of the Association for Computational Linguistics (ACL)},
  year      = {2024},
  eprint    = {2402.11436},
  archivePrefix = {arXiv}
}

@inproceedings{zhang2024smallverifiers,
  title     = {{Small Language Models Need Strong Verifiers to Self-Correct Reasoning}},
  author    = {Yunxiang Zhang and Muhammad Khalifa and Lajanugen Logeswaran and Jaekyeom Kim and Moontae Lee and Honglak Lee and Lu Wang},
  booktitle = {Findings of the Association for Computational Linguistics: ACL},
  year      = {2024},
  eprint    = {2404.17140},
  archivePrefix = {arXiv}
}

@inproceedings{song2025mindgap,
  title     = {{Mind the Gap: Examining the Self-Improvement Capabilities of Large Language Models}},
  author    = {Yuda Song and Hanlin Zhang and Carson Eisenach and Sham Kakade and Dean Foster and Udaya Ghai},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2025},
  eprint    = {2412.02674},
  archivePrefix = {arXiv}
}

@inproceedings{zhang2025genrm,
  title     = {{Generative Verifiers: Reward Modeling as Next-Token Prediction}},
  author    = {Lunjun Zhang and Arian Hosseini and Hritik Bansal and Mehran Kazemi and Aviral Kumar and Rishabh Agarwal},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2025},
  eprint    = {2408.15240},
  archivePrefix = {arXiv}
}

@misc{brown2024monkeys,
  title  = {{Large Language Monkeys: Scaling Inference Compute with Repeated Sampling}},
  author = {Bradley Brown and Jordan Juravsky and Ryan Ehrlich and Ronald Clark and Quoc V. Le and Christopher Ré and Azalia Mirhoseini},
  year   = {2024},
  eprint = {2407.21787},
  archivePrefix = {arXiv},
  primaryClass  = {cs.LG},
  note   = {arXiv preprint arXiv:2407.21787}
}

@misc{stroebl2024limits,
  title  = {{The Limits of Inference Scaling Through Resampling}},
  author = {Benedikt Stroebl and Sayash Kapoor and Arvind Narayanan},
  year   = {2024},
  eprint = {2411.17501},
  archivePrefix = {arXiv},
  primaryClass  = {cs.LG},
  note   = {arXiv preprint arXiv:2411.17501}
}

@inproceedings{du2024debate,
  title     = {{Improving Factuality and Reasoning in Language Models through Multiagent Debate}},
  author    = {Yilun Du and Shuang Li and Antonio Torralba and Joshua B. Tenenbaum and Igor Mordatch},
  booktitle = {International Conference on Machine Learning (ICML), PMLR 235},
  year      = {2024},
  eprint    = {2305.14325},
  archivePrefix = {arXiv}
}

@inproceedings{liang2024mad,
  title     = {{Encouraging Divergent Thinking in Large Language Models through Multi-Agent Debate}},
  author    = {Tian Liang and Zhiwei He and Wenxiang Jiao and Xing Wang and Yan Wang and Rui Wang and Yujiu Yang and Shuming Shi and Zhaopeng Tu},
  booktitle = {Conference on Empirical Methods in Natural Language Processing (EMNLP)},
  year      = {2024},
  eprint    = {2305.19118},
  archivePrefix = {arXiv}
}

@inproceedings{smit2024mad,
  title     = {{Should we be going MAD? A Look at Multi-Agent Debate Strategies for LLMs}},
  author    = {Andries Smit and Paul Duckworth and Nathan Grinsztajn and Thomas D. Barrett and Arnu Pretorius},
  booktitle = {International Conference on Machine Learning (ICML)},
  year      = {2024},
  eprint    = {2311.17371},
  archivePrefix = {arXiv}
}

@inproceedings{wang2024rethinking,
  title     = {{Rethinking the Bounds of LLM Reasoning: Are Multi-Agent Discussions the Key?}},
  author    = {Qineng Wang and Zihao Wang and Ying Su and Hanghang Tong and Yangqiu Song},
  booktitle = {Annual Meeting of the Association for Computational Linguistics (ACL)},
  year      = {2024},
  eprint    = {2402.18272},
  archivePrefix = {arXiv}
}

@inproceedings{choi2025debatevote,
  title     = {{Debate or Vote: Which Yields Better Decisions in Multi-Agent Large Language Models?}},
  author    = {Hyeong Kyu Choi and Xiaojin Zhu and Sharon Li},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2025},
  eprint    = {2508.17536},
  archivePrefix = {arXiv}
}

@misc{zhang2025stopmad,
  title  = {{Stop Overvaluing Multi-Agent Debate -- We Must Rethink Evaluation and Embrace Model Heterogeneity}},
  author = {Hangfan Zhang and Zhiyao Cui and Jianhao Chen and Xinrun Wang and Qiaosheng Zhang and Zhen Wang and Dinghao Wu and Shuyue Hu},
  year   = {2025},
  eprint = {2502.08788},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  note   = {arXiv preprint arXiv:2502.08788}
}

@inproceedings{cemri2025mast,
  title     = {{Why Do Multi-Agent LLM Systems Fail?}},
  author    = {Mert Cemri and Melissa Z. Pan and Shuyi Yang and Lakshya A. Agrawal and Bhavya Chopra and Rishabh Tiwari and Kurt Keutzer and Aditya Parameswaran and Dan Klein and Kannan Ramchandran and Matei Zaharia and Joseph E. Gonzalez and Ion Stoica},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2025},
  eprint    = {2503.13657},
  archivePrefix = {arXiv}
}

@article{li2024moreagents,
  title   = {{More Agents Is All You Need}},
  author  = {Junyou Li and Qin Zhang and Yangbin Yu and Qiang Fu and Deheng Ye},
  journal = {Transactions on Machine Learning Research (TMLR)},
  year    = {2024},
  eprint  = {2402.05120},
  archivePrefix = {arXiv}
}

@inproceedings{chen2024morecalls,
  title     = {{Are More LLM Calls All You Need? Towards Scaling Laws of Compound Inference Systems}},
  author    = {Lingjiao Chen and Jared Quincy Davis and Boris Hanin and Peter Bailis and Ion Stoica and Matei Zaharia and James Zou},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2024},
  eprint    = {2403.02419},
  archivePrefix = {arXiv}
}

@inproceedings{zheng2023judging,
  title     = {{Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena}},
  author    = {Lianmin Zheng and Wei-Lin Chiang and Ying Sheng and Siyuan Zhuang and Zhanghao Wu and Yonghao Zhuang and Zi Lin and Zhuohan Li and Dacheng Li and Eric P. Xing and Hao Zhang and Joseph E. Gonzalez and Ion Stoica},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS), Datasets and Benchmarks Track},
  year      = {2023},
  eprint    = {2306.05685},
  archivePrefix = {arXiv}
}

@inproceedings{wang2024notfair,
  title     = {{Large Language Models are not Fair Evaluators}},
  author    = {Peiyi Wang and Lei Li and Liang Chen and Zefan Cai and Dawei Zhu and Binghuai Lin and Yunbo Cao and Qi Liu and Tianyu Liu and Zhifang Sui},
  booktitle = {Annual Meeting of the Association for Computational Linguistics (ACL)},
  year      = {2024},
  eprint    = {2305.17926},
  archivePrefix = {arXiv}
}

@inproceedings{panickssery2024selfpref,
  title     = {{LLM Evaluators Recognize and Favor Their Own Generations}},
  author    = {Arjun Panickssery and Samuel R. Bowman and Shi Feng},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2024},
  eprint    = {2404.13076},
  archivePrefix = {arXiv}
}

@inproceedings{tan2025judgebench,
  title     = {{JudgeBench: A Benchmark for Evaluating LLM-based Judges}},
  author    = {Sijun Tan and Siyuan Zhuang and Kyle Montgomery and William Y. Tang and Alejandro Cuadron and Chenguang Wang and Raluca Ada Popa and Ion Stoica},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2025},
  eprint    = {2410.12784},
  archivePrefix = {arXiv}
}

@misc{ye2024justice,
  title  = {{Justice or Prejudice? Quantifying Biases in LLM-as-a-Judge}},
  author = {Jiayi Ye and Yanbo Wang and Yue Huang and Dongping Chen and Qihui Zhang and Nuno Moniz and Tian Gao and Werner Geyer and Chao Huang and Pin-Yu Chen and Nitesh V Chawla and Xiangliang Zhang},
  year   = {2024},
  eprint = {2410.02736},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  note   = {arXiv preprint arXiv:2410.02736}
}

@inproceedings{bavaresco2025judges,
  title     = {{LLMs instead of Human Judges? A Large Scale Empirical Study across 20 NLP Evaluation Tasks}},
  author    = {Anna Bavaresco and Raffaella Bernardi and Leonardo Bertolazzi and Desmond Elliott and Raquel Fernández and Albert Gatt and Esam Ghaleb and Mario Giulianelli and Michael Hanna and Alexander Koller and André F. T. Martins and Philipp Mondorf and Vera Neplenbroek and Sandro Pezzelle and Barbara Plank and David Schlangen and Alessandro Suglia and Aditya K Surikuchi and Ece Takmaz and Alberto Testoni},
  booktitle = {Annual Meeting of the Association for Computational Linguistics (ACL)},
  year      = {2025},
  eprint    = {2406.18403},
  archivePrefix = {arXiv}
}

@inproceedings{chen2024mllmjudge,
  title     = {{MLLM-as-a-Judge: Assessing Multimodal LLM-as-a-Judge with Vision-Language Benchmark}},
  author    = {Dongping Chen and Ruoxi Chen and Shilin Zhang and Yinuo Liu and Yaochen Wang and Huichi Zhou and Qihui Zhang and Yao Wan and Pan Zhou and Lichao Sun},
  booktitle = {International Conference on Machine Learning (ICML)},
  year      = {2024},
  eprint    = {2402.04788},
  archivePrefix = {arXiv}
}

@misc{wang2023voyager,
  title  = {{Voyager: An Open-Ended Embodied Agent with Large Language Models}},
  author = {Guanzhi Wang and Yuqi Xie and Yunfan Jiang and Ajay Mandlekar and Chaowei Xiao and Yuke Zhu and Linxi Fan and Anima Anandkumar},
  year   = {2023},
  eprint = {2305.16291},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2305.16291}
}

@inproceedings{zhao2024expel,
  title     = {{ExpeL: LLM Agents Are Experiential Learners}},
  author    = {Andrew Zhao and Daniel Huang and Quentin Xu and Matthieu Lin and Yong-Jin Liu and Gao Huang},
  booktitle = {AAAI Conference on Artificial Intelligence},
  year      = {2024},
  eprint    = {2308.10144},
  archivePrefix = {arXiv}
}

@inproceedings{wang2025awm,
  title     = {{Agent Workflow Memory}},
  author    = {Zora Zhiruo Wang and Jiayuan Mao and Daniel Fried and Graham Neubig},
  booktitle = {International Conference on Machine Learning (ICML)},
  year      = {2025},
  eprint    = {2409.07429},
  archivePrefix = {arXiv}
}

@inproceedings{yang2024bot,
  title     = {{Buffer of Thoughts: Thought-Augmented Reasoning with Large Language Models}},
  author    = {Ling Yang and Zhaochen Yu and Tianjun Zhang and Shiyi Cao and Minkai Xu and Wentao Zhang and Joseph E. Gonzalez and Bin Cui},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2024},
  eprint    = {2406.04271},
  archivePrefix = {arXiv}
}

@inproceedings{suzgun2026dc,
  title     = {{Dynamic Cheatsheet: Test-Time Learning with Adaptive Memory}},
  author    = {Mirac Suzgun and Mert Yuksekgonul and Federico Bianchi and Dan Jurafsky and James Zou},
  booktitle = {Conference of the European Chapter of the Association for Computational Linguistics (EACL)},
  year      = {2026},
  eprint    = {2504.07952},
  archivePrefix = {arXiv}
}

@inproceedings{ouyang2026reasoningbank,
  title     = {{ReasoningBank: Scaling Agent Self-Evolving with Reasoning Memory}},
  author    = {Siru Ouyang and Jun Yan and I-Hung Hsu and Yanfei Chen and Ke Jiang and Zifeng Wang and Rujun Han and Long T. Le and Samira Daruki and Xiangru Tang and Vishy Tirumalashetty and George Lee and Mahsan Rofouei and Hangfei Lin and Jiawei Han and Chen-Yu Lee and Tomas Pfister},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2026},
  eprint    = {2509.25140},
  archivePrefix = {arXiv}
}

@inproceedings{zhang2026ace,
  title     = {{Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models}},
  author    = {Qizheng Zhang and Changran Hu and Shubhangi Upasani and Boyuan Ma and Fenglu Hong and Vamsidhar Kamanuru and Jay Rainton and Chen Wu and Mengmeng Ji and Hanchen Li and Urmish Thakker and James Zou and Kunle Olukotun},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2026},
  eprint    = {2510.04618},
  archivePrefix = {arXiv}
}

@inproceedings{ho2025verilogcoder,
  title     = {{VerilogCoder: Autonomous Verilog Coding Agents with Graph-based Planning and Abstract Syntax Tree (AST)-based Waveform Tracing Tool}},
  author    = {Chia-Tung Ho and Haoxing Ren and Brucek Khailany},
  booktitle = {AAAI Conference on Artificial Intelligence},
  year      = {2025},
  eprint    = {2408.08927},
  archivePrefix = {arXiv}
}

@inproceedings{zhao2025mage,
  title     = {{MAGE: A Multi-Agent Engine for Automated RTL Code Generation}},
  author    = {Yujie Zhao and Hejia Zhang and Hanxian Huang and Zhongming Yu and Jishen Zhao},
  booktitle = {ACM/IEEE Design Automation Conference (DAC)},
  year      = {2025},
  eprint    = {2412.07822},
  archivePrefix = {arXiv}
}

@misc{thakur2023autochip,
  title  = {{AutoChip: Automating HDL Generation Using LLM Feedback}},
  author = {Shailja Thakur and Jason Blocklove and Hammond Pearce and Benjamin Tan and Siddharth Garg and Ramesh Karri},
  year   = {2023},
  eprint = {2311.04887},
  archivePrefix = {arXiv},
  primaryClass  = {cs.PL},
  note   = {arXiv preprint arXiv:2311.04887}
}

@article{blocklove2025edafeedback,
  title   = {{Automatically Improving LLM-based Verilog Generation using EDA Tool Feedback}},
  author  = {Jason Blocklove and Shailja Thakur and Benjamin Tan and Hammond Pearce and Siddharth Garg and Ramesh Karri},
  journal = {ACM Transactions on Design Automation of Electronic Systems (TODAES)},
  year    = {2025},
  eprint  = {2411.11856},
  archivePrefix = {arXiv}
}

@inproceedings{tsai2024rtlfixer,
  title     = {{RTLFixer: Automatically Fixing RTL Syntax Errors with Large Language Models}},
  author    = {Yun-Da Tsai and Mingjie Liu and Haoxing Ren},
  booktitle = {ACM/IEEE Design Automation Conference (DAC)},
  year      = {2024},
  eprint    = {2311.16543},
  archivePrefix = {arXiv}
}

@misc{huang2024veriassist,
  title  = {{Towards LLM-Powered Verilog RTL Assistant: Self-Verification and Self-Correction}},
  author = {Hanxian Huang and Zhenghan Lin and Zixuan Wang and Xin Chen and Ke Ding and Jishen Zhao},
  year   = {2024},
  eprint = {2406.00115},
  archivePrefix = {arXiv},
  primaryClass  = {cs.PL},
  note   = {arXiv preprint arXiv:2406.00115}
}

@inproceedings{xu2024meic,
  title     = {{MEIC: Re-thinking RTL Debug Automation using LLMs}},
  author    = {Ke Xu and Jialin Sun and Yuchen Hu and Xinwei Fang and Weiwei Shan and Xi Wang and Zhe Jiang},
  booktitle = {IEEE/ACM International Conference on Computer-Aided Design (ICCAD)},
  year      = {2024},
  eprint    = {2405.06840},
  archivePrefix = {arXiv}
}

@misc{islam2024aivril,
  title  = {{AIvril: AI-Driven RTL Generation With Verification In-The-Loop}},
  author = {Mubashir ul Islam and Humza Sami and Pierre-Emmanuel Gaillardon and Valerio Tenace},
  year   = {2024},
  eprint = {2409.11411},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2409.11411}
}

@misc{mi2024coopetitivev,
  title  = {{CoopetitiveV: Leveraging LLM-powered Coopetitive Multi-Agent Prompting for High-quality Verilog Generation}},
  author = {Zhendong Mi and Renming Zheng and Haowen Zhong and Yue Sun and Seth Kneeland and Sayan Moitra and Ken Kutzer and Zhaozhuo Xu and Shaoyi Huang},
  year   = {2024},
  eprint = {2412.11014},
  archivePrefix = {arXiv},
  primaryClass  = {cs.LG},
  note   = {arXiv preprint arXiv:2412.11014}
}

@misc{ping2025verimoa,
  title  = {{VeriMoA: A Mixture-of-Agents Framework for Spec-to-HDL Generation}},
  author = {Heng Ping and Arijit Bhattacharjee and Peiyu Zhang and Shixuan Li and Wei Yang and Anzhe Cheng and Xiaole Zhang and Jesse Thomason and Ali Jannesari and Nesreen Ahmed and Paul Bogdan},
  year   = {2025},
  eprint = {2510.27617},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2510.27617}
}

@misc{yu2026chipmate,
  title  = {{ChipMATE: Multi-Agent Training via Reinforcement Learning for Enhanced RTL Generation}},
  author = {Zhongkai Yu and Yichen Lin and Chenyang Zhou and Yuwei Zhang and Kun Zhou and Junxia Cui and Haotian Ye and Zhengding Hu and Zaifeng Pan and Ruiyi Wang and Yujie Zhao and Hejia Zhang and Jingbo Shang and Jishen Zhao and Yufei Ding},
  year   = {2026},
  eprint = {2605.12857},
  archivePrefix = {arXiv},
  primaryClass  = {cs.MA},
  note   = {arXiv preprint arXiv:2605.12857}
}

@misc{du2026seqfeed,
  title  = {{SeqFeed: Improving Agentic RTL Code Generation with Sequential Behavior Feedback}},
  author = {Yuxin Du and Juxin Niu and Tao Hu and Xi Wang and Zhe Jiang and Nan Guan},
  year   = {2026},
  eprint = {2608.16934},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AR},
  note   = {arXiv preprint arXiv:2608.16934}
}

@misc{liu2026verisure,
  title  = {{Veri-Sure: A Contract-Aware Multi-Agent Framework with Temporal Tracing and Formal Verification for Correct RTL Code Generation}},
  author = {Jiale Liu and Taiyu Zhou and Tianqi Jiang},
  year   = {2026},
  eprint = {2601.19747},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AR},
  note   = {arXiv preprint arXiv:2601.19747}
}

@misc{eryilmaz2026chipcraftbrain,
  title  = {{ChipCraftBrain: Validation-First RTL Generation via Multi-Agent Orchestration}},
  author = {Cagri Eryilmaz},
  year   = {2026},
  eprint = {2604.19856},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AR},
  note   = {arXiv preprint arXiv:2604.19856}
}

@misc{tran2026formalrepair,
  title  = {{Open-Source LLM-Driven Formal Verification: A Multi-Agent Pipeline for RTL Repair}},
  author = {Ha Trung Tran},
  year   = {2026},
  eprint = {2607.28877},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AR},
  note   = {arXiv preprint arXiv:2607.28877}
}

@inproceedings{zhu2025codevr1,
  title     = {{QiMeng-CodeV-R1: Reasoning-Enhanced Verilog Generation}},
  author    = {Yaoyu Zhu and Di Huang and Hanqi Lyu and Xiaoyun Zhang and Chongxiao Li and Wenxuan Shi and Yutong Wu and Jianan Mu and Jinghua Wang and Yang Zhao and Pengwei Jin and Shuyao Cheng and Shengwen Liang and Xishan Zhang and Rui Zhang and Zidong Du and Qi Guo and Xing Hu and Yunji Chen},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2025},
  eprint    = {2505.24183},
  archivePrefix = {arXiv}
}

@inproceedings{wang2026verireason,
  title     = {{VeriReason: Reinforcement Learning with Testbench Feedback for Reasoning-Enhanced Verilog Generation}},
  author    = {Yiting Wang and Guoheng Sun and Wanghao Ye and Gang Qu and Ang Li},
  booktitle = {ACM Great Lakes Symposium on VLSI (GLSVLSI)},
  year      = {2026},
  eprint    = {2505.11849},
  archivePrefix = {arXiv}
}

@inproceedings{lai2025analogcoder,
  title     = {{AnalogCoder: Analog Circuit Design via Training-Free Code Generation}},
  author    = {Yao Lai and Sungyoung Lee and Guojin Chen and Souradip Poddar and Mengkang Hu and David Z. Pan and Ping Luo},
  booktitle = {AAAI Conference on Artificial Intelligence},
  year      = {2025},
  eprint    = {2405.14918},
  archivePrefix = {arXiv}
}

@article{lai2026analogcoderpro,
  title   = {{AnalogCoder-Pro: Unifying Analog Circuit Generation and Optimization via Multi-modal LLMs}},
  author  = {Yao Lai and Souradip Poddar and Sungyoung Lee and Guojin Chen and Mengkang Hu and Bei Yu and Ping Luo and David Z. Pan},
  journal = {IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems (TCAD)},
  year    = {2026},
  eprint  = {2508.02518},
  archivePrefix = {arXiv}
}

@inproceedings{zhang2025analogxpert,
  title     = {{AnalogXpert: Automating Analog Topology Synthesis by Incorporating Circuit Design Expertise into Large Language Models}},
  author    = {Haoyi Zhang and Shizhao Sun and Yibo Lin and Runsheng Wang and Jiang Bian},
  booktitle = {International Symposium of Electronics Design Automation (ISEDA)},
  year      = {2025},
  eprint    = {2412.19824},
  archivePrefix = {arXiv}
}

@inproceedings{bao2026analogagent,
  title     = {{AnalogAgent: Self-Improving Analog Circuit Design Automation with LLM Agents}},
  author    = {Zhixuan Bao and Zhuoyi Lin and Jiageng Wang and Jinhai Hu and Yuan Gao and Yaoxin Wu and Xiaoli Li and Xun Xu},
  booktitle = {ACM SIGKDD Conference on Knowledge Discovery and Data Mining (KDD)},
  year      = {2026},
  eprint    = {2603.23910},
  archivePrefix = {arXiv}
}

@misc{pei2026verilogevolve,
  title  = {{Verilog-Evolve: Feedback-Driven and Skill-Evolving Verilog Generation}},
  author = {Zehua Pei and Hui-Ling Zhen and Yu Zhang and Sinno Jialin Pan and Mingxuan Yuan and Bei Yu},
  year   = {2026},
  eprint = {2605.26498},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  note   = {arXiv preprint arXiv:2605.26498}
}

@misc{wang2026veriagent,
  title  = {{VeriAgent: A Tool-Integrated Multi-Agent System with Evolving Memory for PPA-Aware RTL Code Generation}},
  author = {Yaoxiang Wang and Qi Shi and ShangZhan Li and Qingguo Hu and Xinyu Yin and Bo Guo and Xu Han and Maosong Sun and Jinsong Su},
  year   = {2026},
  eprint = {2603.17613},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  note   = {arXiv preprint arXiv:2603.17613}
}

@misc{fang2026drrtl,
  title  = {{Dr. RTL: Autonomous Agentic RTL Optimization through Tool-Grounded Self-Improvement}},
  author = {Wenji Fang and Yao Lu and Shang Liu and Jing Wang and Ziyan Guo and Junxian He and Fengbin Tu and Zhiyao Xie},
  year   = {2026},
  eprint = {2604.14989},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2604.14989}
}

@misc{cheng2026mechmem,
  title  = {{MechMem-RTL: Reusing Verified Mechanism Memories for LLM-Based RTL Repair}},
  author = {Mingyu Cheng and Junjie Gao and Jinhua Cui and Kuncai Zhong},
  year   = {2026},
  eprint = {2607.17053},
  archivePrefix = {arXiv},
  primaryClass  = {cs.SE},
  note   = {arXiv preprint arXiv:2607.17053}
}

@misc{adb2026analogdesignbench,
  title  = {{Long-Horizon Analog Design Bench: Benchmarking Agents on Hours-Long Analog and Mixed-Signal Circuit Design Tasks}},
  author = {{Analog Design Bench Team}},
  year   = {2026},
  eprint = {2609.33356},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2609.33356}
}

@inproceedings{zhou2026explore,
  title     = {{EXPLORE: Exploration with Guided Search for Analog Topology Generation using Language Models}},
  author    = {Guanglei Zhou and Chen-Chia Chang and Yikang Shen and Jonathan Ku and Isaac Jacobson and Jingyu Pan and Yiran Chen and Xin Zhang},
  booktitle = {ACM/IEEE International Symposium on Machine Learning for CAD (MLCAD)},
  year      = {2026},
  eprint    = {2607.13416},
  archivePrefix = {arXiv}
}

@inproceedings{alhasan2026circuitlm,
  title     = {{CircuitLM: A Multi-Agent LLM-Aided Design Framework for Generating Circuit Schematics from Natural Language Prompts}},
  author    = {Khandakar Shakib Al Hasan and Syed Rifat Raiyan and Hasin Mahtab Alvee and Wahid Sadik},
  booktitle = {IEEE International Conference on LLM-Aided Design (ICLAD)},
  year      = {2026},
  eprint    = {2601.04505},
  archivePrefix = {arXiv}
}

@misc{kulkarni2026multmodlm,
  title  = {{MultModLM: A multi-modal benchmark for Large-Language Model based hardware schematic generation}},
  author = {Dhruv Kulkarni and Sai Manoj Pudukotai Dinkarrao},
  year   = {2026},
  eprint = {2606.27666},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AR},
  note   = {arXiv preprint arXiv:2606.27666}
}

@misc{liu2025eeschematic,
  title  = {{EEschematic: Multimodal-LLM Based AI Agent for Schematic Generation of Analog Circuit}},
  author = {Chang Liu and Danial Chitnis},
  year   = {2025},
  eprint = {2510.17002},
  archivePrefix = {arXiv},
  primaryClass  = {cs.LG},
  note   = {arXiv preprint arXiv:2510.17002}
}

@inproceedings{yang2025chartmimic,
  title     = {{ChartMimic: Evaluating LMM's Cross-Modal Reasoning Capability via Chart-to-Code Generation}},
  author    = {Cheng Yang and Chufan Shi and Yaxin Liu and Bo Shui and Junjie Wang and Mohan Jing and Linran Xu and Xinyu Zhu and Siheng Li and Yuxiang Zhang and Gongye Liu and Xiaomei Nie and Deng Cai and Yujiu Yang},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2025},
  eprint    = {2406.09961},
  archivePrefix = {arXiv}
}

@inproceedings{wu2025plot2code,
  title     = {{Plot2Code: A Comprehensive Benchmark for Evaluating Multi-modal Large Language Models in Code Generation from Scientific Plots}},
  author    = {Chengyue Wu and Yixiao Ge and Qiushan Guo and Jiahao Wang and Zhixuan Liang and Zeyu Lu and Ying Shan and Ping Luo},
  booktitle = {Findings of the Association for Computational Linguistics: NAACL},
  year      = {2025},
  eprint    = {2405.07990},
  archivePrefix = {arXiv}
}

@inproceedings{li2025metal,
  title     = {{METAL: A Multi-Agent Framework for Chart Generation with Test-Time Scaling}},
  author    = {Bingxuan Li and Yiwei Wang and Jiuxiang Gu and Kai-Wei Chang and Nanyun Peng},
  booktitle = {Annual Meeting of the Association for Computational Linguistics (ACL)},
  year      = {2025},
  eprint    = {2502.17651},
  archivePrefix = {arXiv}
}

@inproceedings{wu2025visco,
  title     = {{VISCO: Benchmarking Fine-Grained Critique and Correction Towards Self-Improvement in Visual Reasoning}},
  author    = {Xueqing Wu and Yuheng Ding and Bingxuan Li and Pan Lu and Da Yin and Kai-Wei Chang and Nanyun Peng},
  booktitle = {IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)},
  year      = {2025},
  eprint    = {2412.02172},
  archivePrefix = {arXiv}
}

@inproceedings{wei2025diagramagent,
  title     = {{From Words to Structured Visuals: A Benchmark and Framework for Text-to-Diagram Generation and Editing}},
  author    = {Jingxuan Wei and Cheng Tan and Qi Chen and Gaowei Wu and Siyuan Li and Zhangyang Gao and Linzhuang Sun and Bihui Yu and Ruifeng Guo},
  booktitle = {IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)},
  year      = {2025},
  eprint    = {2411.11916},
  archivePrefix = {arXiv}
}

@misc{zhang2025seeitsayit,
  title  = {{See it. Say it. Sorted: Agentic System for Compositional Diagram Generation}},
  author = {Hantao Zhang and Jingyang Liu and Ed Li},
  year   = {2025},
  eprint = {2508.15222},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2508.15222}
}

@misc{wang2026introsvg,
  title  = {{IntroSVG: Learning from Rendering Feedback for Text-to-SVG Generation via an Introspective Generator-Critic Framework}},
  author = {Feiyu Wang and Jiayuan Yang and Zhiyuan Zhao and Da Zhang and Bingyu Li and Peng Liu and Junyu Gao},
  year   = {2026},
  eprint = {2603.09312},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CV},
  note   = {arXiv preprint arXiv:2603.09312}
}

@inproceedings{rodriguez2025rlrf,
  title     = {{Rendering-Aware Reinforcement Learning for Vector Graphics Generation}},
  author    = {Juan A. Rodriguez and Haotian Zhang and Abhay Puri and Aarash Feizi and Rishav Pramanik and Pascal Wichmann and Arnab Mondal and Mohammad Reza Samsami and Rabiul Awal and Perouz Taslakian and Spandana Gella and Sai Rajeswar and David Vazquez and Christopher Pal and Marco Pedersoli},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2025},
  eprint    = {2505.20793},
  archivePrefix = {arXiv}
}

@misc{kaduri2026ir4rl,
  title  = {{Reinforcement Learning from Intermediate Renders for Image-to-Code Generation}},
  author = {Omri Kaduri and Kate Feingold and Phillip Isola and Tali Dekel},
  year   = {2026},
  eprint = {2609.34587},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CV},
  note   = {arXiv preprint arXiv:2609.34587}
}

@inproceedings{reux2025vtikz,
  title     = {{LLM Code Customization with Visual Results: A Benchmark on TikZ}},
  author    = {Charly Reux and Mathieu Acher and Djamel Eddine Khelladi and Olivier Barais and Clément Quinton},
  booktitle = {International Conference on Evaluation and Assessment in Software Engineering (EASE)},
  year      = {2025},
  eprint    = {2505.04670},
  archivePrefix = {arXiv}
}

@misc{reux2026imperfect,
  title  = {{Imperfect Visual Verification for Code Edition : A Case Study on TikZ}},
  author = {Charly Reux and Mathieu Acher and Djamel Eddine Khelladi and Clément Quinton and Olivier Barais},
  year   = {2026},
  eprint = {2606.15693},
  archivePrefix = {arXiv},
  primaryClass  = {cs.SE},
  note   = {arXiv preprint arXiv:2606.15693}
}

@inproceedings{ni2025viscoder,
  title     = {{VisCoder: Fine-Tuning LLMs for Executable Python Visualization Code Generation}},
  author    = {Yuansheng Ni and Ping Nie and Kai Zou and Xiang Yue and Wenhu Chen},
  booktitle = {Findings of the Association for Computational Linguistics: EMNLP},
  year      = {2025},
  eprint    = {2506.03930},
  archivePrefix = {arXiv}
}

@inproceedings{zhu2026autofigure,
  title     = {{AutoFigure: Generating and Refining Publication-Ready Scientific Illustrations}},
  author    = {Minjun Zhu and Zhen Lin and Yixuan Weng and Panzhong Lu and Qiujie Xie and Yifan Wei and Sifan Liu and Qiyao Sun and Yue Zhang},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2026},
  eprint    = {2602.03828},
  archivePrefix = {arXiv}
}

@misc{zhu2026paperbanana,
  title  = {{PaperBanana: Automating Academic Illustration for AI Scientists}},
  author = {Dawei Zhu and Rui Meng and Yale Song and Xiyu Wei and Sujian Li and Tomas Pfister and Jinsung Yoon},
  year   = {2026},
  eprint = {2601.23265},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  note   = {arXiv preprint arXiv:2601.23265}
}

@misc{wu2026paperbananainteract,
  title  = {{PaperBanana-Interact: Scientific Diagram Refinement with Multi-Turn Human Feedback}},
  author = {Xueqing Wu and Ashwin Balasubramanian and Bingxuan Li and Dawei Zhu and Kai-Wei Chang and Yale Song and Yiwen Song and Rui Meng and Tomas Pfister and Nanyun Peng},
  year   = {2026},
  eprint = {2608.30241},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  note   = {arXiv preprint arXiv:2608.30241}
}

@misc{huang2026scifig,
  title  = {{SciFig: Towards Automating Editable Figure Generation for Scientific Papers}},
  author = {Siyuan Huang and Yifan Zhou and Yutong Gao and Zi Yin and Juyang Bai and Xinxin Liu and Rama Chellappa and Chun Pong Lau and Cheng Peng and Sayan Nag and Shraman Pramanick},
  year   = {2026},
  eprint = {2601.04390},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2601.04390}
}

@misc{zhao2026crafter,
  title  = {{Crafter: A Multi-Agent Harness for Editable Scientific Figure Generation from Diverse Inputs}},
  author = {Haozhe Zhao and Shuzheng Si and Zhenhailong Wang and Zheng Wang and Liang Chen and Xiaotong Li and Zhixiang Liang and Maosong Sun and Minjia Zhang},
  year   = {2026},
  eprint = {2605.30611},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CV},
  note   = {arXiv preprint arXiv:2605.30611}
}

@inproceedings{hu2024sketchpad,
  title     = {{Visual Sketchpad: Sketching as a Visual Chain of Thought for Multimodal Language Models}},
  author    = {Yushi Hu and Weijia Shi and Xingyu Fu and Dan Roth and Mari Ostendorf and Luke Zettlemoyer and Noah A Smith and Ranjay Krishna},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2024},
  eprint    = {2406.09403},
  archivePrefix = {arXiv}
}

@inproceedings{liu2024eoh,
  title     = {{Evolution of Heuristics: Towards Efficient Automatic Algorithm Design Using Large Language Model}},
  author    = {Fei Liu and Xialiang Tong and Mingxuan Yuan and Xi Lin and Fu Luo and Zhenkun Wang and Zhichao Lu and Qingfu Zhang},
  booktitle = {International Conference on Machine Learning (ICML), PMLR 235},
  year      = {2024},
  eprint    = {2401.02051},
  archivePrefix = {arXiv}
}

@inproceedings{ye2024reevo,
  title     = {{ReEvo: Large Language Models as Hyper-Heuristics with Reflective Evolution}},
  author    = {Haoran Ye and Jiarui Wang and Zhiguang Cao and Federico Berto and Chuanbo Hua and Haeyeon Kim and Jinkyoo Park and Guojie Song},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2024},
  eprint    = {2402.01145},
  archivePrefix = {arXiv}
}

@inproceedings{zhang2024ahdeps,
  title     = {{Understanding the Importance of Evolutionary Search in Automated Heuristic Design with Large Language Models}},
  author    = {Rui Zhang and Fei Liu and Xi Lin and Zhenkun Wang and Zhichao Lu and Qingfu Zhang},
  booktitle = {International Conference on Parallel Problem Solving from Nature (PPSN)},
  year      = {2024},
  eprint    = {2407.10873},
  archivePrefix = {arXiv}
}

@misc{novikov2025alphaevolve,
  title  = {{AlphaEvolve: A coding agent for scientific and algorithmic discovery}},
  author = {Alexander Novikov and Ngân Vũ and Marvin Eisenberger and Emilien Dupont and Po-Sen Huang and Adam Zsolt Wagner and Sergey Shirobokov and Borislav Kozlovskii and Francisco J. R. Ruiz and Abbas Mehrabian and M. Pawan Kumar and Abigail See and Swarat Chaudhuri and George Holland and Alex Davies and Sebastian Nowozin and Pushmeet Kohli and Matej Balog},
  year   = {2025},
  eprint = {2506.13131},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2506.13131}
}

@misc{li2026greedy,
  title  = {{Greedy Is a Strong Default: Agents as Iterative Optimizers}},
  author = {Yitao Li},
  year   = {2026},
  eprint = {2603.27415},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  note   = {arXiv preprint arXiv:2603.27415}
}

@inproceedings{feng2026frontierco,
  title     = {{FrontierCO: Real-World and Large-Scale Evaluation of Machine Learning Solvers for Combinatorial Optimization}},
  author    = {Shengyu Feng and Weiwei Sun and Shanda Li and Ameet Talwalkar and Yiming Yang},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2026},
  eprint    = {2505.16952},
  archivePrefix = {arXiv}
}

@misc{yang2026aris,
  title  = {{ARIS: Autonomous Research via Adversarial Multi-Agent Collaboration}},
  author = {Ruofeng Yang and Yongcan Li and Shuai Li},
  year   = {2026},
  eprint = {2605.03042},
  archivePrefix = {arXiv},
  primaryClass  = {cs.SE},
  note   = {arXiv preprint arXiv:2605.03042}
}

@article{romeraparedes2024funsearch,
  title   = {{Mathematical discoveries from program search with large language models}},
  author  = {Romera-Paredes, Bernardino and others},
  journal = {Nature},
  year    = {2024},
  doi     = {10.1038/s41586-023-06924-6},
  note    = {Published online Dec. 2023 (OpenAlex). Complete the author list from the DOI record before use}
}
```
