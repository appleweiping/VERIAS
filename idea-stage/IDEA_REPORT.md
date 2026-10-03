# IDEA REPORT — Netlist → analog schematic generation (inverse of Masala-CHAI)

Run: idea-discovery / 2026-10-02 · Executor: Claude Opus 5.5 · Reviewer: Claude Fable 5.1 (user-mandated; same vendor,
different model — independence recorded as `cross-model/same-vendor`) · Venue: DAC 2027 (abstract 2026-11-11, paper 2026-11-18)

Inputs: `RESEARCH_BRIEF.md`, Masala-CHAI paper (E:\DAC\2411.14299v3.pdf) + repo, literature files `idea-stage/lit/A–E`.

## Literature landscape
<a id="literature-landscape"></a>

**Inverse direction (image → netlist)** is crowded: Masala-CHAI (YOLOv8 + deep-Hough nets + prompt tuning + verification;
~2.1k→7.5k textbook schematics; GED similarity), AMSNet/AMSnet 2.0 (894 / 2,686 circuits, positional info), Netlistify
(MLCAD'25 best artifact), Image2Net (NED metric, 104 verified pairs), SINA (96.7%). Independent re-tests report Masala-CHAI
at 35.5% (SINA) / 46.2% (Image2Net) — readers are imperfect, which matters for "visual round-trip" evaluation.

**Forward direction (netlist → schematic)** — the direction of this project — is thin but now contested:
| work | approach | evaluation | weakness we target |
|---|---|---|---|
| Schemato (MLCAD'25) | fine-tuned Llama → LTspice .asc | 117 circuits; CSR 76%, GED 0.35 | connectivity fails > 5 parts; no readability metric |
| EEschematic (arXiv'25, MIT code) | Gemini MLLM placement + Visual-CoT | 3 circuits, author-judged aesthetics | no scale, no baselines, no metrics |
| Weave (arXiv Jul'26, MIT code) | deterministic elkjs Sugiyama + patterns + round-trip verify | 117 + 3,460 LTspice demos; 100%/88.4% exact | no readability / analog conventions / human study; generic RLC/BJT |
| Hsu & Lin (MLCAD'22) | block classification + RL | small | pre-LLM; patented |
| Patents (Cadence, Mentor) | template-based, power-top/ground-bottom | — | conventions themselves are known |

**Key gap.** No method (i) draws *transistor-level analog* schematics that follow designer conventions (mirror-symmetric
matched pairs, mirror/cascode stacks, rails, signal flow) **and** guarantees exact connectivity, (ii) at scale (tens of devices
and beyond), (iii) with *quantitative* readability/convention metrics and comparisons against strong baselines, (iv) with an
editable industry-neutral output. LLMs know circuit semantics but are bad at coordinates (our pilot: LLM-direct exact ≤ 12%);
solvers are good at geometry but blind to semantics.

**Protocol norms to meet** (lit E): tiers by device count, # solved / exact rate, ≥4 backbones, ablations on weak+strong
backbones, cost (tokens, $, s) — rarely reported by others —, variance over seeds, limitations section, related-work matrix.

## Ranked ideas
<a id="ranked-ideas"></a>

1. **[CHOSEN] Neuro-symbolic schematic agent ("LLM decides semantics, solver decides geometry, verifier decides truth").**
   Rule-based structure recognition → LLM *Schematic Intent* (ports, functional blocks, signal-flow order, symmetry,
   relative relations, label nets) → CP-SAT placement encoding analog conventions → negotiated-congestion maze routing with
   junction semantics → LVS-style round-trip through the emitted draw.io file (correct by construction, safe-mode ladder) →
   metric-and-image-driven critic that revises the intent, accepting only improvements. Plus the first benchmark + metric
   suite for netlist→schematic readability (exactness, crossings/bends/area, 6 analog-convention metrics, visual round-trip by
   VLM/Masala-CHAI-style readers, pairwise preference), and a data-engine use case for image→netlist.
   *Novelty*: first to combine verified correctness with designer conventions at scale; first quantitative readability study;
   first to close the loop with image→netlist readers. *Feasibility*: engine works (see pilot).
2. Fine-tuned small LLM emitting schematics (Schemato++) — rejected: Schemato/Weave show text-to-geometry fails at scale;
   no compute for large fine-tunes on shared GPUs; cannot guarantee correctness.
3. Purely algorithmic convention-aware engine — strong but less novel vs Weave + patents; kept as our rules-only ablation.
4. RL placement (Hsu & Lin style) — prior art, slow, needs training per circuit family.
5. Diffusion/image generation of schematic pictures — no editability or verification; rejected.

## Pilot evidence (2026-10-02)
- Engine (rules-only): **100% strict connectivity isomorphism** (bulk included) on 91 stratified AnalogGenie circuits
  (S/M/L/XL tiers, up to 72 devices), verified by re-reading the emitted draw.io file.
  Mean crossings S 0.36 / M 6.1 / L 16.8 / XL 46.5 after negotiated rip-up-and-reroute (−27–33% vs. greedy routing).
- LLM-direct (Claude Sonnet 5 drawing coordinates over the same symbol library): exact 12% (S), 0% (M/L/XL); many
  wire-through-symbol / dangling-end violations — reproduces the Schemato/GPT-4o failure mode.
- LLM intent (pre-fix pilot, Sonnet 5): on 16–38-device circuits it cut crossings 20→3 (ag0001) and wirelength −30%
  (ag0777) vs rules-only; on small circuits no gain. Full numbers: `runs/pilot2` (pending).

## Novelty verification
<a id="novelty-verification"></a>
Reviewer claude-fable-5-1 (fresh context, file paths only; full text `idea-stage/REVIEW_round0_fable.md`).
**Verdict: PROCEED WITH CAUTION.** Closest: Weave (verified connectivity, ELK layout — not novel vs it: round-trip
verification, safe-mode ladder, label fallback), Hsu & Lin MLCAD'22 (block classification + RL; already measured bends/
crossings — our "first quantitative readability study" claim is withdrawn), EEschematic (MLLM placement + visual loop).
Novel: analog conventions as constraints with exactness guarantee, LLM semantic intent with isolated effect, scale,
readability evidence from humans / independent readers / reference drawings, open benchmark. Missed related work added:
CircuitLM (2601.04505), OmniSch (2604.00270), AMSnet-q, AnalogRetriever, PCBnet.

## External critical review
<a id="external-critical-review"></a>
Score 5.5/10 as planned → ~7/10 with the minimum experiment set. Must-fix: circular convention metrics (report as objective
satisfaction; headline from preference / round-trip / reference agreement / human study), isolate LLM effect at matched
budget, wire Circuits-LTSpice + human references, neutral judge prompt, general crossing definition, report weave_self_match,
disclose labels/ladder, commit results. Bottom line: **proceed** (with caution). Plan: `refine-logs/EXPERIMENT_PLAN.md`.
Post-review finding (2026-10-02): LLM rail-role inference matters — on an LDO (ag1197) the LLM identified VIN1 as the supply,
crossings 34 → 14 vs rules-only; intent schema extended with explicit `rails`.
