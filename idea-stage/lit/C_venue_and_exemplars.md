# C. Venue facts (DAC 2027) and exemplar-paper anatomy

Prepared 2026-10-02 for the Netlist2Schematic DAC submission (LLM/agent generation of analog schematic diagrams from SPICE netlists, i.e. the inverse of Masala-CHAI, arXiv 2411.14299).

Legend: **VERIFIED** = read on the official page/paper on 2026-10-02. **UNVERIFIED** = from secondary sources or inference; re-check before relying on it.

---

## Part 1. Venue facts: DAC 2027 (64th DAC)

The DAC 2027 Call for Contributions is published. All facts below were read directly from dac.com on 2026-10-02 (VERIFIED) unless marked otherwise.

### 1.1 Conference
| Item | Value | Source |
|---|---|---|
| Name | DAC 2027, 64th Design Automation Conference ("The Chips to Systems Conference") | https://dac.com/2027 |
| Dates | **July 11-14, 2027** | https://dac.com/2027 (home page banner) |
| Location | **San Jose McEnery Convention Center, San Jose, California** | https://dac.com/2027/travel/venue |
| Call for Contributions hub | 9 tracks: Research Manuscripts, Research Special Sessions, Research Panels, Tutorials, Workshops, Engineering Track Presentations, Engineering Track Special Sessions, DAC Pavilion, Exhibitor Forum | https://dac.com/2027/authors/call-for-contributions |

### 1.2 Research Manuscript track (the one we target)
Main page: **https://dac.com/2027/program/research-manuscript-submissions**
Submission site: **https://softconf.com/dac27/research**
Categories page (linked): https://dac.com/2027/program/research-topics

**Timeline (all 5:00 PM US Pacific):**
| Date | Milestone |
|---|---|
| **Wed Nov 11, 2026** | **Abstract registration**: title, ~100-word abstract, ALL co-authors (names, affiliations, countries, emails), COIs with TPC. Manuscript may also be uploaded then. |
| **Wed Nov 18, 2026** | **Full manuscript deadline**. No author additions/re-ordering after this. "No opportunity for resubmission to correct any issues." |
| Feb 22, 2027 | Accepted manuscript IDs published on DAC website |
| Mar 08, 2027 | Accept/reject notifications |
| Mar 22, 2027 | Manuscript confirmation due |
| Mar 31, 2027 | Proceedings (camera-ready) deadline |
| Apr 10, 2027 | Author registration deadline |
| Apr 15 / May 14 / May 21, 2027 | Draft slides / slide feedback / final slides |
| Jul 11, 2027 | DAC begins |

For reference, DAC 2026 used the same calendar (abstract Nov 11, 2025; manuscript Nov 18, 2025, extended to Nov 19, 2025 after a softconf outage; notification Mar 9, 2026), see https://dac.com/2026/research-manuscript-submissions. Do not count on an extension.

**Page limit and format (VERIFIED, DAC 2027 page + FAQ):**
- **6 pages of content + 1 additional page for references only** ("The page limit of the submissions is 6+1, not 7"). Any non-reference content on page 7 => **desk rejection**. Only one page of references is allowed (plan for about 25-35 refs in IEEE style).
- Double-column, **9 or 10-pt font**, PDF only, single PDF file (manuscript + reference page).
- **Template: IEEE templates** (link on the CFP: https://www.ieee.org/conferences/publishing/templates). In practice, use IEEEtran in conference mode; Overleaf "IEEE Conference Template": https://www.overleaf.com/latex/templates/ieee-conference-template/grfzhhncsfqn (URL checked, HTTP 200).
  - **CHANGE FROM DAC 2026:** DAC 2026 required the **ACM template** (https://www.acm.org/publications/proceedings-template, i.e. acmart/sigconf) and ACM authorship policy. The DAC 2027 page now says **IEEE Templates** and an **IEEE Copyright Form**. Do not reuse a DAC'26 acmart skeleton. There is no DAC-specific LaTeX class linked. (VERIFIED by comparing both pages on 2026-10-02.)
- The submitted draft "must leave enough space to include authors, acknowledgements, and other identifying information for the final version without exceeding the 6-page limit". Budget about 4-6 lines for the author block.
- The final version's length and content "should not be significantly different" from the submission.
- The paper "will be reviewed as a finished manuscript. Preliminary submissions will be at a disadvantage."

**Double-blind rules (VERIFIED):**
- No author names or affiliations anywhere in the manuscript or abstract. Violations are **desk-rejected**.
- Cite your own prior work **in the third person**. "Omitted for blind review" is **not permitted**.
- **Strip PDF metadata** of author info.
- Citing your own *unpublished* papers is not allowed. Instead, use the **Disclosure Process**: list related unpublished, under-review, or accepted-not-yet-published papers at submission and upload their PDFs. The TPC Chair checks overlap without revealing identity. Failure to disclose counts as omission of closely related work.
- **arXiv preprints are allowed**, but authors must make "all reasonable efforts" to stay compliant with double-blind review. Do not publicize the arXiv version as "submitted to DAC", and keep a different title/figures if possible (team practice, not a rule).
- Anonymous code links: the CFP says nothing about code or artifact links. Common practice is an anonymized repo (e.g. anonymous.4open.science). UNVERIFIED as an official allowance; keep the paper self-contained.

**Supplementary material (VERIFIED, FAQ):** "Six pages only, or is additional 4-page supplemental material allowed?" Answer: all Research Track submissions are subject to the 6-page limit plus 1 page of references, in a single PDF. **No supplementary material or appendix is allowed.** Everything (prompts, dataset statistics, ablations) must fit in 6 pages, so the paper has to be compressed.

**Other rules (VERIFIED):**
- At most 20 research manuscripts per individual. TPC members are limited to 5 (and 3 per own subcommittee).
- COI definition: advisor/advisee; co-authors within 24 months; same institution; co-PIs within 2 years; close personal relationship. Wrong or omitted COIs lead to desk reject.
- No dual submission. A journal extension may be submitted only after the DAC decision (the FAQ suggests after the first day of the conference).
- Accepted papers need a full (non-student) speaker registration, an **in-person** presentation, and a **poster** at the poster session. Publication in IEEE Xplore and ACM DL depends on this.
- Acceptance rate: "20-25% for the past several years", uniform across areas.
- **AI/LLM-use policy:** LLM-generated content (text, figures, images, code) must be disclosed in a separate section headed **"Content Generated by AI"**, naming the LLMs and the sections involved. Editing, grammar, translation, and retrieval are generally exempt (disclosure recommended). LLMs cannot be authors. For an LLM-for-EDA paper, keep this section separate from the method's own use of LLMs.
- **New in DAC 2027: LLM-assisted review pilot.** Organizers (not reviewers) generate one LLM report per paper after human reviews are locked. It is used only as a reference in PC discussion and does not score papers or decide acceptance. Implication: write claims that a machine summarizer can verify (explicit contribution bullets, explicit numbers, explicit limitations).

**Review criteria as stated by DAC (VERIFIED). Use as the paper's acceptance checklist:**
1. Quality of the technical contribution (design, solution, methodology).
2. Originality. "Comparisons with other approaches are also important to justify the advancement claimed."
3. Significance, "described by measurable quantitative criteria (runtime for tools, optimality of results, time for design process steps, simplification or automation of manual effort, etc.)".
4. Experimental evidence. "Results supported by evidence in industry-strength designs or widely accepted benchmarks with measurable criteria are highly desirable, if not essential."
5. "A good discussion of limitations of the approach", i.e. an explicit Limitations paragraph is expected.
6. Writing quality, organization, clarity.

### 1.3 Which category fits "AI for analog design / LLM agents for netlist-to-schematic"
DAC 2027 topic areas: AI, Design (DES), EDA, Security (SEC), Systems (SYS). The submitter selects one primary category, up to 2 topic areas, and up to 3 keywords. The TPC may reassign papers.

Relevant DAC 2027 categories (VERIFIED from the 2027 CFP text):
- **AI1. AI/ML Frontiers for Hardware Design**
  - **AI1.1 Benchmarks, data sets, and model evaluation for EDA** (fits if the paper's main contribution is a netlist-to-schematic benchmark plus metrics)
  - **AI1.2 Agentic AI for synthesis, physical design, and circuit design** (fits an agentic netlist-to-schematic system best)
  - AI1.5 AI-based chip design flow automation; AI1.6 Foundation models for EDA
  - The AI-area blurb explicitly invites "Agentic AI for verification, synthesis, physical design and flow automation, foundation models for EDA, as well as benchmarks, data sets, and model evaluation for EDA".
- **EDA6. Analog CAD, Simulation, Verification and Test**
  - **EDA6.4 AI/ML for analog design automation** (fits best if the paper is framed as an analog CAD tool)
  - EDA6.1 Analog, mixed-signal, and RF design methodologies; EDA6.2 Automated synthesis, place and route, and optimization of analog designs (schematic placement and routing is an analog P&R-like problem)
- (Less suitable: DES4.3 Analog circuits and data converters. That category is for circuit design results, not tools.)

**Recommendation:**
- Primary category **AI1.2** (agentic circuit design), secondary topic area EDA. Keywords: "AI and Machine Learning", "Analog & Mixed-signal Design", plus "Verification & Validation" if correctness checking (LVS-style netlist equivalence) is central.
- Choose **EDA6.4** as primary instead if the contribution is mainly an analog-CAD algorithm (placement/routing engine plus LLM) rather than an agent.
- Choose **AI1.1** if the dataset/benchmark is the main contribution.

Practical note: AI1.x has many LLM-for-RTL papers, so analog schematic generation will look novel there. EDA6 reviewers are analog CAD experts, so they will expect comparison to analog P&R or symmetry-aware placement and to commercial schematic generators.

### 1.4 Research track vs Engineering track
| | Research Manuscript track | Engineering Tracks (Front-End, Back-End, IP, Systems & Software) |
|---|---|---|
| Deliverable | 6+1-page double-blind paper | **100-200-word abstract + exactly 6 PowerPoint slides (16:9)**; no paper |
| Deadline | Abstract Nov 11, 2026; paper Nov 18, 2026 | **Jan 11, 2027** |
| Publication | IEEE Xplore + ACM DL proceedings | **Not in proceedings**; slides/posters archived on dac.com |
| Review | Double-blind TPC, 20-25% acceptance | Practitioner committee; presentation or poster ("poster gladiator") |
| Fit for us | Primary target (novel algorithm/agent + quantitative evaluation) | Fallback or companion: **Back-End track BE.09 "Analog, Mixed-Signal, and RF Design"** explicitly covers analog/custom, and "use of ML/AI in ... custom implementation tools and flows is highly relevant". The Front-End track is RTL/verification oriented. |
| Notes | The FAQ says the research track has a DES focus; design-practice work, or work that misses the deadline, can go to the Engineering Tracks | Presenters register by Apr 10, 2027 |
Sources: https://dac.com/2027/program/engineering-track-presentations, https://dac.com/2027/program/back-end-track-submissions, https://dac.com/2027/program/front-end-design-track-submissions (VERIFIED).

Also: papers rejected from the research track may be **invited as Work-in-Progress (WIP) posters**, which are not published (FAQ, VERIFIED).

---

## Part 2. Exemplar papers: anatomy

**Provenance warning.** Three background extraction agents were reading arXiv HTML versions of these papers, but they had not returned when this report had to be delivered. Items marked VERIFIED (venues, links, headline numbers) were confirmed in this session through web search or arXiv snippets. All per-paper anatomy details (section lists, table counts, backbones, n-samples) come from prior knowledge and are **UNVERIFIED**. Re-read the arXiv HTML before citing any of those numbers.

### 2.1 Directly on-topic: circuit-diagram generation and understanding (most important)

| # | Paper | Venue/year | Link | Code | Task / headline |
|---|---|---|---|---|---|
| A1 | **Schemato: An LLM for Netlist-to-Schematic Conversion** (Matsuo, ..., Servadei; Sony) | **MLCAD 2025** (per search snippet; UNVERIFIED in proceedings) | https://arxiv.org/abs/2411.13899 ; https://ai.sony/publications/schemato-an-llm-for-netlist-to-schematic-conversion | UNVERIFIED | SPICE netlist -> LTspice `.asc` text schematic. **76% compilation success vs 63% for SOTA LLMs** (VERIFIED snippet) |
| A2 | **EEschematic: Multimodal-LLM Based AI Agent for Schematic Generation of Analog Circuit** | arXiv 2510.17002 (Oct 2025); venue UNVERIFIED | https://arxiv.org/abs/2510.17002 | https://github.com/eelab-dev/EEschematic | SPICE netlist -> human-editable schematic. The MLLM identifies substructures (few-shot examples) and decides relative placement and orientation; a custom wiring algorithm rebuilds connectivity; the agent then iterates with visual feedback |
| A3 | **Masala-CHAI: A Large-Scale SPICE Netlist Dataset for Analog Circuits by Harnessing AI** (Bhandari, ..., Garg, Karri; NYU) | arXiv 2411.14299 (v5, Mar 2025); final venue **UNVERIFIED** (possibly ICLAD 2025) | https://arxiv.org/abs/2411.14299 | open-sourced per abstract (URL UNVERIFIED) | Schematic image -> SPICE netlist. Three steps: labeling, prompt tuning, netlist verification. **7,500 schematics from 10 textbooks**. Fine-tuned models give **+46% Pass@1 in AnalogCoder** (VERIFIED snippet) |
| A4 | **AMSNet: Netlist Dataset for AMS Circuits** | IEEE LAD 2024 (UNVERIFIED) | https://arxiv.org/abs/2405.09045 | UNVERIFIED | Transistor-level AMS schematic-image -> netlist dataset |
| A5 | **Netlistify: Transforming Circuit Schematics into Netlists with Deep Learning** | MLCAD 2025 (UNVERIFIED) | arXiv id UNVERIFIED | UNVERIFIED | Image -> netlist (detector + net extraction) |
| A6 | **Image2Net** (datasets + benchmark + hybrid framework) | 2025 (id/venue UNVERIFIED) | search "Image2Net analog circuit diagram netlist" | UNVERIFIED | Image -> netlist |
| A7 | **AnalogMaster: LLM-based Automated Analog IC Design Framework from Image to Layout** | arXiv 2604.20916 (2026); venue UNVERIFIED | https://arxiv.org/abs/2604.20916 | UNVERIFIED | Image -> netlist -> sizing -> layout. **GPT-5 Pass@1 92.9% / Pass@5 99.9%** on netlist extraction (VERIFIED snippet) |
| A8 | **SINA: Fully Automated Circuit Schematic Image to Netlist Generator Using AI** | arXiv 2607.01609 (2026) | https://arxiv.org/abs/2607.01609 | UNVERIFIED | Image -> netlist |
| A9 | **NetlistBench: Evaluating LLM Reliability in SPICE Netlist Recognition and Manipulation** | arXiv 2608.12197 (2026) | https://arxiv.org/abs/2608.12197 | UNVERIFIED | Benchmark of LLM netlist understanding (useful for metric design) |

**Novelty implication (important).** Netlist-to-schematic is **no longer an empty niche**. Schemato (MLCAD'25) and EEschematic (2025, open source) are direct prior work, and a DAC 2027 paper must compare against both experimentally. Possible points of differentiation:
1. A correctness guarantee via round-trip LVS: schematic -> exported netlist -> graph isomorphism with the input.
2. Designer-convention-aware readability metrics, validated against human ratings.
3. Scaling to larger and hierarchical circuits. Both priors appear to target small textbook circuits (UNVERIFIED).
4. A benchmark built by inverting Masala-CHAI/AMSNet image-netlist pairs, so the textbook drawing serves as the human reference.

Classic and commercial baselines to cite and, where possible, run:
- Cadence Virtuoso `File > Import > Spice` with schematic generation (spiceIn).
- Concept Engineering/Altair **SpiceVision PRO**, which turns SPICE netlists into "clean, easy-to-read transistor-level schematics" (https://community.altair.com/discussion/33805/altairs-spicevision-pro-helping-chip-designers-at-the-spice-level).
- Template-matching patents: US 8,504,953 (analog netlist schematic generation) and US 10,769,328 / 11,645,438 (template-driven schematic from a netlist).
- Graphviz/ELK layered layout as an algorithmic lower bound.
- Readability metrics: Purchase (1997) found edge crossings to be the most important aesthetic, ahead of bends and symmetry (https://research.monash.edu/en/publications/which-aesthetic-has-the-greatest-effect-on-human-understanding/).

### 2.2 LLM/ML for analog topology and netlist generation

| # | Paper | Venue | Link / code | Anatomy notes (UNVERIFIED unless stated) |
|---|---|---|---|---|
| B1 | **AnalogCoder: Analog Circuit Design via Training-Free Code Generation** (Lai, ..., Pan, Luo) | **AAAI 2025** | https://arxiv.org/abs/2405.14918 ; https://github.com/laiyao1/AnalogCoder | LLM writes PySpice code. Feedback-enhanced flow plus a circuit-tool library. **24-task benchmark** (amps, op-amps, oscillators, filters, ...). Metrics: **Pass@1/Pass@5** from repeated sampling plus "# solved circuits" (about 20/24). Compares **~10-15 LLMs**. Ablations remove feedback, the tool library, or prompt parts. Masala-CHAI follows this template: a big LLM x task table, pass@k, and an ablation table. |
| B2 | **AnalogCoder-Pro** | arXiv 2508.02518; venue UNVERIFIED | https://arxiv.org/abs/2508.02518 | Multimodal (waveform-image) feedback + sizing optimization; joint topology + sizing |
| B3 | **AnalogGenie** (Gao, Cao, Yang, Zhang) | **ICLR 2025** | https://arxiv.org/abs/2503.00205 ; https://github.com/xz-group/AnalogGenie | Pin-level graph -> Eulerian-circuit token sequence; GPT-style pretraining + PPO fine-tuning. About 3k+ real topologies, augmented. Metrics: validity %, scalability (#devices), novelty %, FoM. Baselines: CktGNN, LaMAGIC, AnalogCoder. Lesson: the circuit serialization is the core contribution, and scalability in #devices is a headline axis. |
| B4 | **LaMAGIC** (Chang, ..., Chen, Zhang; Duke/IBM) | **ICML 2024** | https://arxiv.org/abs/2407.18269 | Fine-tuned seq2seq LM (Flan-T5) for 3/4/5-component power converters. Core ablation compares **circuit formulations** (naive/canonical/matrix ...). Metric: success rate within spec tolerance. Lesson: compare netlist serializations fed to the LLM. |
| B5 | **AnalogXpert** (PKU/MSRA) | arXiv 2412.19824; venue UNVERIFIED | https://arxiv.org/abs/2412.19824 | Subcircuit library + block-level CoT design + proofreading. Pass@k vs GPT-4o/AnalogCoder on real-world tasks. Its stage/block decomposition matches schematic block recognition. |
| B6 | **Artisan: Automated Operational Amplifier Design via Domain-specific LLM** (Chen, ..., Yang, Zeng; Fudan) | **DAC 2024** (VERIFIED via citation snippet) | ACM DL/IEEE Xplore (DOI UNVERIFIED); no arXiv found | Fine-tuned domain LLM (bond-graph circuit representation, ToT/CoT data). Compared with GPT-3.5/4 and humans on success rate and design time. The only confirmed DAC-format exemplar here. Expected layout (UNVERIFIED): 3 contributions, dataset construction, method, 2-3 tables + 1-2 figures. |
| B7 | **SPICEPilot** (NJIT) | arXiv 2410.20553; venue UNVERIFIED | https://arxiv.org/abs/2410.20553 | PySpice dataset/benchmark; pass@k over several LLMs |
| B8 | **CktGNN** | ICLR 2024 | https://arxiv.org/abs/2308.16406 | Two-level GNN for op-amp topology; Open Circuit Benchmark (about 10k op-amps); a benchmark-dataset precedent |

### 2.3 LLM agents for analog sizing and flows (DAC/ICCAD exemplars for experiment design)

| # | Paper | Venue | Link | Anatomy notes (UNVERIFIED unless stated) |
|---|---|---|---|---|
| C1 | **ADO-LLM** (Yin, ..., Li; UCSB) | **ICCAD 2024** | https://arxiv.org/abs/2406.18770 | LLM in-context proposals inside a BO loop. A few circuits (two-stage amp, comparator, ...). FoM vs #simulations curves over seeds. Baselines: BO, LLM-only. Lesson: sample-efficiency curves with mean +/- std. |
| C2 | **AnaFlow** | **ICCAD 2025** (Munich; VERIFIED via snippet) | https://arxiv.org/abs/2511.03697 | Multi-agent sizing with reasoning, learning from optimization history. Baselines: BO/RL. Explainability is shown through reasoning-trace case studies. |
| C3 | **LEDRO** (MIT/IBM) | arXiv 2411.12930; venue UNVERIFIED | https://arxiv.org/abs/2411.12930 | LLM design-space reduction + optimizer; many topologies across 2 nodes; generality is the headline |
| C4 | **AmpAgent** | arXiv 2409.14739; venue UNVERIFIED | https://arxiv.org/abs/2409.14739 | Literature-analysis, math-reasoning, and sizing agents; porting multi-stage amps across processes |
| C5 | **EEsizer** (same group as EEschematic) | arXiv 2509.25510 / 2504.11497; venue UNVERIFIED | https://arxiv.org/abs/2509.25510 | Closed loop of LLM, simulator, and analysis functions, with several LLMs compared. Useful for anticipating EEschematic's evaluation style. |
| C6 | 2026: **AnalogAgent** (2603.23910), **ATLAS** SAR-ADC template-constrained agents (2607.14165), **AaLLM** (2608.13472) | venues UNVERIFIED | arXiv | ATLAS shows that direct prompting yields connectivity hallucinations and that grounded, feedback-based synthesis is needed. This motivates deterministic connectivity in our method. |

### 2.4 Cross-paper anatomy patterns (synthesized; typical values, UNVERIFIED per paper)
- **Section skeleton (DAC/ICCAD):**
  1. Introduction: problem, failure of existing tools, teaser Fig. 1, 3-4 contribution bullets.
  2. Background / Related Work.
  3. Problem Formulation + Metrics.
  4. Method: overview figure + 3-4 subsections, one per module/agent.
  5. Experimental Setup: benchmark, metrics, baselines, LLMs, cost.
  6. Results: main table, backbones, ablation, scalability, case study.
  7. Limitations + Conclusion.
- **Method figure:** a left-to-right 3-5-stage pipeline with LLM boxes and deterministic tool boxes visually separated, plus a verifier -> LLM feedback arrow. Agent papers draw separate agent boxes with message arrows. In recent papers Fig. 1 is a teaser showing the problem and the failure of a naive LLM.
- **Floats:** DAC 6-pagers have about 5-8 floats (3-4 figures + 3-4 tables). ICLR/ICML/AAAI papers move extras to appendices, which DAC does not allow.
- **Experiment matrix:**
  - Benchmark: 20-30 items in tiers, or a large dataset with a held-out split.
  - Methods: 3-5 baselines + ours.
  - Backbones: 4-8 at DAC (AnalogCoder-style papers use 10-15).
- **Robustness:**
  - pass@1/pass@5 from n = 5-20 samples per task (unbiased estimator), or mean +/- std over 3-10 seeds.
  - Temperature always stated.
- **Cost:** recent papers report #LLM calls, tokens, $/task, and wall-clock; older ones report only #simulations. DAC criteria explicitly value runtime and the reduction of manual effort.
- **Limitations:** often under one paragraph. DAC 2027 explicitly lists it as a review criterion.

---

## Part 3. What a strong DAC 2027 paper on LLM netlist-to-schematic generation must contain

### 3.1 Format budget (6 pages + 1 reference page, IEEE 2-column 10pt)
- About **4,500-5,500 words** of body text plus captions (about 900-1,000 words per full text page; floats take about 35-45% of the area).
- **6-8 floats** (about 4 figures + 3-4 tables) and 25-35 references.
- Page plan:

| Section | Pages | Floats |
|---|---|---|
| Introduction | 0.9 | Fig. 1 teaser |
| Background / Related Work | 0.5 | |
| Problem formulation + metrics | 0.5 | |
| Method | 1.6 | Fig. 2 overview + algorithm box |
| Setup | 0.5 | Table I benchmark stats |
| Results | 1.8 | Tables II-IV, Figs. 3-4 |
| Limitations + Conclusion | 0.2 | |
| "Content Generated by AI" disclosure (if applicable) | 2-3 lines | |

### 3.2 Checklist

**Contributions (3-4 measurable bullets):**
- [ ] **Problem.** Netlist -> schematic as *correct-by-construction, convention-aware* layout. Position explicitly against Schemato (text `.asc` generation, compile-rate metric) and EEschematic (MLLM placement + visual feedback).
- [ ] **Method.** A hybrid agent:
  - The LLM does functional-block recognition (diff pair, mirror, cascode, load, bias, output stage) and the floorplan (left-to-right signal flow, VDD top / GND bottom, symmetry axes).
  - A deterministic placer/router guarantees connectivity.
  - A verifier/critic loop runs round-trip netlist equivalence and aesthetic checks, with optional VLM visual critique.
- [ ] **Benchmark.**
  - Inverse Masala-CHAI/AMSNet: netlist + textbook drawing as the human reference.
  - Tiered by device count (<=10, 11-30, 31-100, >100 / hierarchical).
  - Plus perturbed variants (renamed nets/devices, shuffled lines) to test contamination robustness.
- [ ] **Headline numbers in the abstract.** For example: 100% connectivity correctness; X% fewer crossings than Virtuoso/SpiceVision/EEschematic; experts preferred ours in Y% of cases; cost $Z and T s per schematic.

**Metrics:**
- [ ] *Correctness:*
  - parse/compile rate (Schemato's metric);
  - **round-trip LVS / graph-isomorphism pass rate** (device types + terminals);
  - missing, extra, or shorted nets.
- [ ] *Readability (automatic):* wire crossings (primary, per Purchase'97), bends, total wire length, overlaps (symbol-symbol, label-wire), grid alignment, symmetry score for diff pairs and mirrors, signal-flow compliance, supply-rail convention compliance, area. If a composite score is used, justify its weights.
- [ ] *Similarity to the human reference:* relative-position agreement of matched devices/blocks vs the textbook drawing.
- [ ] *Human study:*
  - blinded pairwise preference or Likert ratings by >=5 analog designers on >=30 schematics;
  - inter-rater agreement (Krippendorff's alpha / Fleiss' kappa);
  - optionally a task-based test (time to identify function / locate a node).
- [ ] *VLM-as-judge:* only if calibrated against human scores (report the correlation).
- [ ] *Efficiency:* wall-clock, #LLM calls, tokens, $ per schematic, #feedback iterations.

**Baselines (at least 4-5):**
- [ ] Virtuoso spiceIn schematic generation.
- [ ] SpiceVision PRO (if no license, say so).
- [ ] KiCad/SKiDL or netlistsvg-style auto-placement.
- [ ] Graphviz/ELK layered layout.
- [ ] LLM-direct zero/few-shot (`.asc` or coordinate JSON) with the same backbones.
- [ ] **Schemato** (released model or re-implementation).
- [ ] **EEschematic** (open source; run it).

**Backbones:** 4-6 total: 2-3 frontier closed models and 2-3 open models (7B-72B). Show that the pipeline lifts weak models, and state exact versions and dates.

**Statistical robustness:**
- [ ] n = 5 samples per netlist (or 3 full runs), reported as mean +/- std, with pass@1/pass@5 for correctness.
- [ ] Temperature and placer seeds stated.
- [ ] Binomial/sign test on human preferences.

**Ablations (one table):**
- [ ] Without block recognition (flat device graph).
- [ ] Without the deterministic router (LLM wires directly): shows connectivity collapse.
- [ ] Without the verifier/critic loop, and with 1/3/5 feedback iterations.
- [ ] Visual feedback vs text-only feedback.
- [ ] Number of few-shot exemplars / retrieval.
- [ ] Netlist serialization variants (cf. LaMAGIC).

**Scalability (one figure):** correctness, crossings, runtime, and tokens vs device count (10 -> 200+), including hierarchical subcircuits (op-amp in LDO/bandgap; SAR-ADC blocks). This is where LLM-direct and Schemato-style methods should break down.

**Case-study figure:**
- Circuits: a two-stage Miller op-amp or folded-cascode OTA, plus one larger circuit (bandgap or LDO).
- Side by side: textbook reference | Virtuoso/SpiceVision | LLM-direct | EEschematic | Ours.
- Annotate the recognized blocks and include a short reasoning-trace excerpt (AnaFlow-style explainability).

**Cost analysis:**
- $/schematic, tokens, and s/schematic vs commercial-tool runtime.
- Vs manual drawing time: a small timing study (2-3 designers x 5 circuits) addresses DAC's "automation of manual effort" criterion.

**Robustness and contamination:** report results on perturbed netlists and on non-textbook circuits (generator-produced topologies, e.g. AnalogGenie-style, or industrial-like netlists).

**Downstream utility (bonus):** show that a VLM can recover the netlist from our schematic (Masala-CHAI-style round trip) or answer circuit-function questions about it. This demonstrates machine and human readability.

**Limitations paragraph (a DAC review criterion):**
- Symbol-library coverage (BJTs, passives, sources, behavioral blocks).
- Very large flat netlists.
- Subjective conventions.
- LLM non-determinism, API cost, and model version drift.
- Textbook bias of the benchmark.
- Output-format dependence (LTspice `.asc` vs Virtuoso OA vs KiCad).

**Reproducibility:** release the benchmark and evaluator. An anonymized link is common practice, but the CFP is silent on it (UNVERIFIED as an allowance). Summarize the prompts in the paper itself, since no appendix is allowed.

### 3.3 Typical numbers to aim for
- 6 + 1 pages, about 5k words, about 7 floats, about 30 references.
- Benchmark: >=100 netlists in 3-4 tiers, plus a >1k Masala-CHAI-derived set for automatic metrics.
- >=30 schematics in the human study.
- 4-6 backbones, 4-5 baselines, about 5 ablation variants, n = 5 samples, >=5 raters.

### 3.4 Timeline (about 6.5 weeks to the deadline)

| Date (2026) | Milestone |
|---|---|
| Oct 16 | Benchmark + evaluator frozen |
| Oct 30 | All main runs + baselines done |
| Nov 6 | Human study + ablations done |
| **Nov 11, 5 PM PT** | Abstract + COIs on https://softconf.com/dac27/research |
| **Nov 18, 5 PM PT** | PDF submitted |

Before submitting the PDF, check: IEEE template, the 6+1 page rule, PDF metadata, and third-person self-citations.

---
### Sources (main)
- DAC 2027 research CFP: https://dac.com/2027/program/research-manuscript-submissions
- DAC 2027 CFC hub: https://dac.com/2027/authors/call-for-contributions
- DAC 2027 venue: https://dac.com/2027/travel/venue
- DAC 2027 Engineering Tracks: https://dac.com/2027/program/engineering-track-presentations
  - Back-End track: https://dac.com/2027/program/back-end-track-submissions
  - Front-End track: https://dac.com/2027/program/front-end-design-track-submissions
- DAC 2026 CFP (ACM template, for comparison): https://dac.com/2026/research-manuscript-submissions
- IEEE templates: https://www.ieee.org/conferences/publishing/templates
  - Overleaf IEEE Conference Template: https://www.overleaf.com/latex/templates/ieee-conference-template/grfzhhncsfqn
- Papers: arXiv links in the tables above.
