# E. Paper anatomy of exemplar / competitor papers (condensed, 2026-10-02)

Source: three sub-agent surveys (Groups A/B/C) that read arXiv PDFs/HTML; venue facts checked via arXiv
comment/journal-ref, Crossref, publisher pages. Items not re-verified are marked UNVERIFIED.

## 1. Direct competitors (netlist -> schematic)

| Work | Venue | Code | Output | Method | Eval scale | Headline | Gaps we exploit |
|---|---|---|---|---|---|---|---|
| Schemato (Matsuo et al., Sony) arXiv 2411.13899 | MLCAD 2025 | none | LTspice .asc text | Llama-3.1-8B LoRA fine-tune on 10.4k .asc | 117 Circuits-LTSpice | CSR 76% vs GPT-4o 63%; GED score 0.35 | connectivity breaks >5 comps; no readability metric; GED only on compilable; single greedy run |
| EEschematic (Liu & Chitnis, Edinburgh) arXiv 2510.17002 | preprint (UNVERIFIED venue) | github.com/eelab-dev/EEschematic (MIT) | JSON -> renderer | Gemini-2.0-Flash, 6 few-shot substructures, Visual-CoT placement then wiring | 3 circuits (inverter, 5T-OTA, telescopic) x10 trials | 9/10 correct; aesthetics 9/8/5 of 10 (author-judged) | tiny eval, subjective aesthetics, no baselines, 1 backbone, no cost |
| Weave (Gulgonul) arXiv 2607.03835 | preprint (Jul 2026) | github.com/senolgulgonul/weave | LTspice .asc | deterministic: net classification + elkjs Sugiyama + placement patterns + round-trip verify + safe-mode ladder | 117 Circuits-LTSpice + 3,460 ADI demo .asc | 100% compile & connectivity on 117; 88.4% exact on ADI corpus | no readability/aesthetic metrics, no human study, no analog conventions (diff-pair symmetry, mirrors, cascode stacks), generic RLC/BJT circuits |
| Hsu & Lin | MLCAD 2022 | ? | analog schematic | building-block classification + RL placement | small | scored on block compliance, bends, crossings | pre-LLM; patented by AnaGlobe (US 12,475,291) |
| Classic | ICCAD'92 (Lee & McNamee), ICCD'96 (Arsintescu), D&T'93 | - | - | heuristics, symmetry-based analog visualization | - | - | cite as lineage |
| Patents | Cadence US 7,917,877; Mentor US 8,504,953 | - | - | template-based analog schematic generation, power-top/ground-bottom | - | - | conventions are known; our novelty is LLM semantic planning + verified constraint solving + evaluation |

Commercial: Cadence Virtuoso schematic generation from netlist, SpiceVision PRO (not runnable here; mention).

## 2. Inverse direction (image -> netlist): readers for our visual round-trip
- Masala-CHAI (arXiv 2411.14299 v1–v5; venue UNVERIFIED): YOLOv8 + Deep-Hough nets + prompt tuning + verification; ~7.5k schematics/10 textbooks (repo releases ~1.8k images only); AnalogCoder Pass@1 +46%. Independent tests: SINA reports 35.5% accuracy for Masala-CHAI on 40 IC schematics; Image2Net reports 46.15% for the CHAI crossing rule.
- AMSNet (LAD 2024): 894 schematics; AMSnet 2.0 (arXiv 2505.09155): 2,686 circuits with images, Spectre netlists, *positional information* (closest to ground-truth human layouts).
- Netlistify (MLCAD 2025 Best Artifact; github NYCU-AI-EDA/Netlistify; HF dataset 100k synthetic images): YOLOv8 + ResNet orientation + DETR wires.
- Image2Net (arXiv 2508.13157): 2,914 images, 104 manually verified netlist pairs; NED metric = GED/(N_dev+N_net+N_port); success = NED 0.
- SINA (arXiv 2607.01609): YOLO + CCL + EasyOCR + GPT-4o, 96.7% netlist accuracy.
- AMSNet convention: crossing without dot = not connected (our generator and extractor follow it).

## 3. Community protocol norms (from AnalogCoder, AnalogCoder-Pro, AnalogXpert, SPICEPilot, AnalogGenie, LaMAGIC, ADO-LLM, AnaFlow, LEDRO, AmpAgent, EEsizer, AnalogAgent, TOPCELL)
- Benchmarks with difficulty tiers by device count; per-tier results; # solved; Pass@k with stated n (15–30) and temperature.
- 4–8 backbones (closed + open) inside the same framework; ablation on a weak and a strong backbone.
- Deterministic checker feeding the LLM loop (AnalogXpert proofreading; AnalogCoder 4-check flow); success-vs-iterations curve.
- Cost is almost never reported (tokens, $, wall-clock) — reporting it is a differentiator. Variance across seeds rarely reported.
- Large synthetic auto-checked set + small real/hand-checked set (AnalogXpert 2000 + 30).
- Honest negative results build credibility (TOPCELL per-cell loss, AnaFlow wall-clock).
- DAC-format exemplars: Artisan (DAC'24), TOPCELL (DAC'26: LLM makes discrete structural decisions, deterministic engine guarantees correctness — same philosophy as ours), AnalogXpert/SPICEPilot (6-page IEEE).

## 4. Figure/table plan distilled
- Fig.1 teaser: same netlist drawn by LLM-direct / Weave-style layered / ours, with metric overlays.
- Fig.2 pipeline with explicit verify + visual-critique loop and iteration cap.
- Related-work checkmark matrix (netlist input, schematic output, editable, verified connectivity, analog conventions, visual feedback, readability metrics, scale).
- Main table by complexity tier x methods x {exact connectivity, readability, conventions, cost}.
- Ablation table (2 backbones), with/without visual feedback table, success-vs-rounds curve, scalability plot, best/worst-of-N gallery, cost table.

## 5. DAC 2027 facts (verified on dac.com/2027/program/research-manuscript-submissions, 2026-10-02)
- Abstract (≈100 words) + co-authors: Nov 11, 2026 5pm PT; full paper: Nov 18, 2026 5pm PT.
- 6 pages + 1 page references only, two-column, 9/10 pt, **IEEE template** (changed from ACM in 2026), double-blind,
  no supplementary material, mandatory section "Content Generated by AI" if LLM content used.
- Topic: AI1.2 agentic AI for circuit design (alt. EDA6.4 AI/ML for analog design automation).
