# Topic B survey: LLMs and agents for analog circuit design and EDA (2024-2026)

Prepared 2026-10-18 for the ANCHOR DAC 2027 submission (LLM-assisted analog schematic generation from SPICE netlists: CP-SAT placement and routing with analog drawing conventions, independent verification of the saved file, and an LLM that proposes functional arrangements).

**Method.**
- Metadata was checked against arXiv (export API), Crossref, OpenAlex, PMLR/mlanthology and GitHub. Method and result details were read from arXiv HTML full texts where noted, plus the local Masala-CHAI clone (`E:\DAC_ANCHOR\refs\Masala-CHAI`).
- Numbers are self-reported by each paper unless stated otherwise.
- Tags:
  - **[V]** = existence, authors and venue verified.
  - **[V-arXiv]** = verified arXiv preprint, no peer-reviewed venue found.
  - **UNVERIFIED** = could not be confirmed.

**Relation to the previous survey** (`idea-stage/lit/C,D,E`). It listed most Topic B papers in one or two lines and left several venues UNVERIFIED. This file resolves those venues (§0), adds depth (knowledge injection, verification, LLM vs. non-LLM evidence), and adds about 35 papers from 2025-2026 that were missing.

---

## 0. Status corrections to the previous survey

| Item | Previous survey | Now | Source |
|---|---|---|---|
| **EEschematic** (direct competitor) | preprint, venue UNVERIFIED | **IEEE ISCAS 2026**, pp. 822-826, DOI 10.1109/ISCAS66217.2026.11562002 [V] | Crossref/OpenAlex |
| Schemato | MLCAD 2025 | confirmed: MLCAD 2025, pp. 1-7, DOI 10.1109/MLCAD65511.2025.11189059 [V] | Crossref |
| AnalogCoder-Pro | venue UNVERIFIED | **IEEE TCAD 2026** (early access), DOI 10.1109/TCAD.2026.3673493 [V]; code public: github.com/laiyao1/AnalogCoderPro | Crossref, repo README |
| AnalogXpert | venue UNVERIFIED | **ISEDA 2025**, pp. 772-777, DOI 10.1109/ISEDA65950.2025.11100627 [V] | Crossref |
| SPICEPilot | venue UNVERIFIED | **IEEE ICRC 2024**, pp. 1-6, DOI 10.1109/ICRC64395.2024.10937006 [V] | Crossref |
| LEDRO | venue UNVERIFIED | **IEEE ICLAD 2025**, pp. 141-148, DOI 10.1109/ICLAD65226.2025.00011 [V] (also a DAC'25 WIP poster per the arXiv comment) | Crossref, arXiv |
| EEsizer | venue UNVERIFIED | **IEEE TCAS-I 73(6):3825-3834, 2026**, DOI 10.1109/TCSI.2025.3646359 [V]; the earlier version (arXiv 2504.11497) is **NEWCAS 2025**, pp. 90-94 [V] | Crossref |
| Artisan | DOI UNVERIFIED | **DAC 2024**, pp. 1-6, DOI 10.1145/3649329.3655903 [V]. Authors: Zihao Chen, Jiangli Huang, Yiting Liu, Fan Yang, Li Shang, Dian Zhou, Xuan Zeng (Fudan) | Crossref |
| AMSNet | author list UNVERIFIED | **IEEE LAD 2024**, DOI 10.1109/LAD62341.2024.10691781. Authors: Zhuofu Tao, Yichen Shi, ..., Ting-Jung Lin, Lei He [V] | Crossref |
| AMSnet-KG | arXiv | **ACM TODAES 30(6), 2025**, DOI 10.1145/3736166 [V] | Crossref |
| AMSnet 2.0 | "LAD25" | **IEEE ICLAD 2025**, pp. 242-248, DOI 10.1109/ICLAD65226.2025.00014 [V] | Crossref |
| AmpAgent | venue UNVERIFIED | still arXiv only (2409.14739); no venue found | arXiv, Crossref |
| Masala-CHAI | venue UNVERIFIED | still arXiv only (v5, Mar 2025). **New: repo "Pipeline V2" (May 2026)** adds a multi-agent pipeline with an LLM judge (§3.4) | local clone README |
| CIRCUIT benchmark | arXiv | still arXiv only; also an MIT thesis (DSpace 1721.1/159084) | search |
| TOPCELL "DAC'26" (E_paper_anatomy §3) | stated as DAC'26 | **UNVERIFIED**: arXiv 2604.14237 exists; no DAC 2026 listing found | search |

---

## 1. Taxonomy of the field (2024-2026)

1. **Netlist/code generation agents** (spec → SPICE/PySpice; topology only, or topology plus sizing): AnalogCoder → AnalogCoder-Pro, SPICEPilot, AnalogXpert, AnalogAgent, AnalogSAGE, Atelier, Artisan, AMSnet-KG flow, AaLLM, ATLAS (SAR ADC), White-Op.
2. **Learned topology generators** (fine-tuned or trained LMs, RL): LaMAGIC, LaMAGIC2, AnalogGenie, AnalogGenie-Lite, CircuitSynth, AutoCircuit-RL, LLM-SPICEMixer (LLM as a GA operator).
3. **LLM + optimizer for sizing:** ADO-LLM, LEDRO, AmpAgent, EEsizer, AnaFlow, TopoSizing, LLM-USO, AutoSizer, AgenticSizing, SABLE.
4. **Domain LLMs and data:** AnalogSeeker, Artisan-LLM, Masala-CHAI, AMSNet / AMSnet 2.0 / AMSnet-KG.
5. **Understanding benchmarks** (text and multimodal): CIRCUIT, AMSbench, CircuitSense, MMCircuitEval, Circuit-MLLM, CircuitReason-1k, OmniSch, MultModLM.
6. **Topology and functional-block recognition** (LLM, GNN, rules): GENIE-ASI, Dăescu et al. (AICCONF'25), TopoSizing hierarchy, AgenticSizing decomposer, AnaFlow "Matching Finder"; GNN/rule lineage: GANA, Kunal ICCAD'20, Chen DAC'21, Xu TCAS-I'24, FUBOCO/ACST, DICE.
7. **Adjacent LLM schematic generation** (closest to ANCHOR; Topic A covers it in depth): EEschematic, Schemato, CircuitLM, PCBSchemaGen, SchGen, MultModLM.
8. **General evidence on agents, self-correction and LLM-in-search:** Huang ICLR'24, Wang ACL'24, Cemri NeurIPS'25, Zhang PPSN'24.

---

## 2. Netlist/code generation agents

### 2.1 AnalogCoder [V]
- **Citation:** Y. Lai, S. Lee, G. Chen, S. Poddar, M. Hu, D. Z. Pan, P. Luo. *AnalogCoder: Analog Circuit Design via Training-Free Code Generation.* AAAI 2025, 39(1):379-387. arXiv 2405.14918.
- **Problem:** natural-language task → working analog circuit, with functional correctness only; no sizing optimization.
- **Innovation:** the first training-free LLM agent that emits **PySpice Python** (the authors argue LLMs write Python better than SPICE).
  - A feedback-enhanced flow.
  - A **circuit tool library**: successful designs are stored as subcircuits, keyed by task description and spec, with code and calling method as the value. The LLM selects subcircuit IDs from a library table for composite tasks.
- **Knowledge injection:**
  - One-shot example (two-stage amplifier).
  - CoT "design plan first".
  - Domain tips: bulk tied to source, bias from Vth, no AC sources, VDD = 5 V.
  - Subcircuit library.
- **Verification:** four deterministic checks feed the LLM, with up to 3 generations:
  1. Requirement check (I/O, required components).
  2. Simulation plus operating point (floating nodes, transistor regions).
  3. DC sweep (signal path).
  4. Task-specific function test (gain, oscillation, ...).
- **Benchmark:** 24 tasks (`problem_set.tsv`, read from the repo):
  - Easy 1-8: CS/CD/CG/cascode amps, inverters, current source.
  - Medium 9-13: Miller two-stage, diff-pair with mirror load, cascode mirror.
  - Hard 14-24: two-stage diff op-amp, telescopic, RC/Wien oscillators, integrator/differentiator/adder/subtractor, Schmitt, VCO, PLL.
  - Every circuit is small (about ≤15 devices, plus subcircuit composition).
- **Metrics:** Pass@1 / Pass@5 and # solved.
- **Results:**
  - GPT-4o-based: 20/24 solved, Pass@1 66.1. The README lists Claude-3.5: 22 solved, 76.1.
  - Ablations (GPT-3.5): removing the feedback flow drops Pass@1 21.4 → 12.8; removing the one-shot context drops it to 8.1.
  - Tool library (GPT-4o): 15 → 20 solved.
  - Fine-tuning GPT-3.5: Pass@1 21.4 → 28.1, solved count unchanged.
- **Non-LLM baseline:** none (they argue sizing belongs to BO/RL).
- **Limitations:** small circuits; no layout or schematic; correctness is functional via ngspice, not structural.
- **Repo:** github.com/laiyao1/AnalogCoder (MIT). `problem_check/` holds the testbenches; the benchmark is reused by SPICEPilot, Masala-CHAI, AnalogAgent and AMSbench.

### 2.2 AnalogCoder-Pro [V]
- **Citation:** Y. Lai, S. Poddar, S. Lee, G. Chen, M. Hu, B. Yu, P. Luo, D. Z. Pan. IEEE TCAD 2026, DOI 10.1109/TCAD.2026.3673493. arXiv 2508.02518.
- **Innovation:** a multimodal diagnose-and-repair loop.
  - A 5th check: matplotlib **waveform images** are sent to an MLLM.
  - The tool library is kept.
  - The LLM turns the netlist into a parameterized template with ranges, which is then sized by **Optuna TPE BO (1,000 trials)** after a multi-resolution bias search.
- **Benchmark:** 28 tasks, 13 circuit types, BPTM 45 nm.
- **Results:**
  - GPT-5: 28/28, Pass@1 91.1 / Pass@5 98.6.
  - Ablations (GPT-4.1-nano): removing the feedback flow gives 25 → 19 solved; removing the library gives 25 → 20.
  - MLLM waveform assistance: Pass@1 +6.1 (Claude-3.7), +4.9 (GPT-4.1).
  - Sizing FoM vs AnalogCoder: 14.5 vs 2.6 (DeepSeek-V3).
- **No pure-BO baseline:** the LLM's contribution to sizing over BO is not isolated.
- **Repo:** github.com/laiyao1/AnalogCoderPro (public; license not stated on the README).

### 2.3 SPICEPilot [V]
- **Citation:** D. Vungarala, S. Alam, A. Ghosh, S. Angizi. IEEE ICRC 2024. arXiv 2410.20553.
- **Method:**
  - A "Pilot Prompt" carries hardware knowledge and PySpice coding guidance.
  - Error comments are fed back to the LLM.
  - A **human expert fixes trivial errors**.
  - Recurring errors are folded back into the prompt.
  - Tiers by transistor count: ≤10 / 11-25 / 26-45 / >45. The benchmark has 60 circuits.
- **Results on the AnalogCoder 24:** Claude-3.5 Pass@1 79.8 vs AnalogCoder 52.2 average; Hard tier 47.7 vs 33.9.
- **Limitations:**
  - Human in the loop.
  - Functional targets such as gain are often unmet.
  - An internal inconsistency in the closed-model test set size.
- **Repo:** github.com/ACADLab/SPICEPilot (MIT).

### 2.4 AnalogXpert [V]
- **Citation:** H. Zhang, S. Sun, Y. Lin, R. Wang, J. Bian (PKU/MSRA). ISEDA 2025. arXiv 2412.19824.
- **Problem:** practical topology synthesis from **structure requirements** (stage count, given blocks) at the subcircuit level.
- **Method:**
  - A subcircuit library (from RLATS plus textbooks).
  - Two-step CoT: block selection, then block connection.
  - Similarity-retrieved in-context examples.
  - **Rule-based, deterministic proofreading** over 10 terminal-typed block classes (current-in, current-out, voltage). Its error messages go back to the LLM, iterated up to 10 rounds.
- **Benchmark:** 30 real topologies (from a commercial tool; human-checked) plus 2,000 synthetic (random library compositions; rule-checked).
- **Results:** 40% synthetic / 23% real, vs GPT-4o 3% / 3% and AnalogCoder 8% / 6%.
  - **Ablation: removing proofreading drops synthetic success 40% → 7%.** Proofreading 1/5/10 rounds gives 11/26/40%. Removing CoT+ICL gives 31%.
- **Takeaway for ANCHOR:** the deterministic checker, not the LLM, drives most of the gain. Synthetic grading uses the same rules as the proofreader (a circularity).
- **Code:** none found.

### 2.5 AnalogAgent [V-arXiv]
- **Citation:** Z. Bao, Z. Lin, J. Wang, J. Hu, Y. Gao, Y. Wu, X. Li, X. Xu. arXiv 2603.23910 (Mar 2026).
- **Method:** a training-free multi-agent system (MAS) with **self-evolving memory (SEM)**.
  - Code Generator.
  - Design Optimizer: runs multi-stage checks for requirements, DC operating point, DC sweep, function and waveform.
  - Knowledge Curator: distills mostly *failure-derived corrective rules* into an "Adaptive Design Playbook".
- **Benchmark:** 30 tasks adapted from AnalogCoder/-Pro (Easy 1-8, Medium 9-13, Hard 14-30).
- **Results (Pass@1):**
  - AnalogAgent: 92.0 (Gemini-2.5-Flash), 97.4 (GPT-5).
  - Baselines: AnalogCoder-Pro 81.7 / 88.6; AnalogCoder 47.6 / 60.8; SPICEPilot 50.1.
  - Qwen3-8B: 23.3 → 72.1.
- **Ablation:** with both MAS and SEM removed, Pass@1 is 50.4; the full system gives 92.0. MAS alone lifts Hard 34.5 → 68.8 (the table/text mapping is ambiguous).
- **Code:** the anonymous artifact repo cited in the paper (github.com/artifact-repro/analogagent-artifact) returns **404**.

### 2.6 AnalogSAGE [V-arXiv]
- **Citation:** Z. Wang, J. Gao, W. Fu, X. Guo, X. Zhang (WashU). arXiv 2512.22435.
- **Method:**
  - Three agents: topology selection (vector+BM25 retrieval plus LLM ranking), topology refinement (PySpice edits plus a structural check of ports, terminal counts, dangling nodes and ngspice loadability), and parameter optimization (BO+GA, 150 sims per topology).
  - Four memory layers: evolution, introspection, stage-context compression, and design experience with RAG over about 10k ISSCC-derived papers.
- **Benchmark:** 10 op-amp spec tasks on SKY130 + ngspice. Pass means every spec is met exactly.
- **Results (pass rate / Pass@1):** AnalogSAGE 100/96; reconstructed "Artisan-style" 70/46; AnalogCoder-Pro 10/2; SPICEPilot 0/0. **No non-LLM optimizer-only baseline.**
- **Repo:** github.com/xz-group/AnalogSAGE (public). The repo also hosts AutoSizer and AnalogGym task series.

### 2.7 Atelier [V]
- **Citation:** J. Shen, Z. Chen, J. Zhuang, J. Huang, F. Yang, L. Shang, Z. Bi, C. Yan, D. Zhou, X. Zeng (Fudan). IEEE TCAD 45(1):31-44, Jan 2026 (online May 2025), DOI 10.1109/TCAD.2025.3573228. TechRxiv preprint 172668168.
- **Method:**
  - General LLMs plus a **compact, task-oriented knowledge base** distilled from literature through user-defined templates.
  - Specialized agents (analysis, topology selection, topology modification, parameter tuning, decision) arranged in a **graph-of-thoughts**, with self-reflection, backtracking and tools.
- **Claim:** beats black-box optimizers, general LLMs and LLM methods on success rate, quality and runtime. Full text not accessed (paywalled); numbers not checked.
- **Use:** downstream harness for AnalogSeeker.

### 2.8 Artisan [V]
- **Citation:** Z. Chen et al. (Fudan). DAC 2024, DOI 10.1145/3649329.3655903.
- **Method:**
  - A domain LLM (secondary sources say Llama2-7B base).
  - A **bidirectional representation** that aligns netlist topology with structural and functional semantics (natural-language descriptions).
  - ToT/CoT design as a hierarchical QA sequence carried out by multi-agent interaction.
  - A curated op-amp dataset; gm/Id sizing (secondary sources).
- **Claim:** beats optimization-based methods and general LLMs on success rate, performance and interpretability; up to **50.1× faster**.
- **Code:** "will be released", but no public repo was found.
- **Relevance:** DAC-format exemplar. Its bidirectional netlist-to-function description is the inverse of ANCHOR's "functional arrangement" proposals.

### 2.9 AMSnet-KG [V]
- **Citation:** Y. Shi, Z. Tao, Y. Gao, T. Zhou, C. Chang, Y. Wang, B. Chen, G. Zhang, A. Liu, Z. Yu, T.-J. Lin, L. He. ACM TODAES 30(6):1-37, 2025. arXiv 2411.13560.
- **Method:** a Neo4j knowledge graph over the AMSnet schematics and netlists.
  - Global annotations (architecture, specialties) and **local annotations (pin functions, building blocks, symmetry/sizing constraints)**.
  - The LLM turns a design strategy into query triplets and then Cypher; topology is assembled by net-name matching.
  - Spectre simulation plus Optuna BO (≤2,000 sims); regeneration on failure.
- **Results:** two case studies.
  - Op-amp: 5T first stage fails; a telescopic first stage meets gain > 80 dB etc.
  - StrongARM comparator: meets specs.
  - Annotations cut free parameters 19 → 15 and 22 → 10.
- **No no-KG baseline.**
- **Relevance to ANCHOR:** its building-block and symmetry annotations on real schematics could serve as gold for convention metrics.

### 2.10 Other 2026 generation agents (brief)
- **ATLAS** [V-arXiv]: D. V. Kochar, H.-S. Lee, A. P. Chandrakasan. *Towards Reliable AI-Assisted Analog Design: Template-Constrained LLM Agents for SAR ADC Generation.* arXiv 2607.14165.
  - Shows qualitatively that **direct prompting**, multimodal prompting and fine-tuned models produce mis-wired comparators (shorted inputs, wrong PMOS/NMOS counts).
  - Remedy: **template-constrained generation**. Templates fix comparator and DAC topologies; the LLM selects and integrates. A rule engine plus Spectre loop checks the result, and humans validate testbenches.
  - Achieves 8-bit designs at 45 and 65 nm; the 10-bit design misses SINAD. No LLM-vs-template ablation.
- **White-Op** [V-arXiv]: Z. Chen et al. (Fudan). arXiv 2601.21321.
  - LLM agents perform **symbolic** op-amp behavioral design, with explicit "hypothetical constraints" for pole-zero simplification, then solve numerically and verify in HSPICE.
  - 9 topologies; 8.52% prediction error.
  - **Honest result:** black-box GA/BO/RL reach **2.87-11.72× higher behavioral-level FoM**, but lose phase margin after transistor mapping in 5-7 of 9 topologies. White-Op stays functional in all.
  - The claimed repo github.com/zhchenfdu/whiteop returns **404**.
- **AaLLM** [V-arXiv]: M. A. Habib, R. Hart, M. Fayazi. arXiv 2608.13472. End-to-end multi-agent workflow, RAG built automatically from papers and textbooks, plus a Seq2Seq topology model; claims 3-4.5× fewer SPICE calls than multi-agent pipelines. Not read in full.
- **AnalogMaster** [V-arXiv]: X. R. Qin et al. arXiv 2604.20916. Image → netlist → sizing → placement → routing; 15 circuits; GPT-5 Pass@1 92.9%.
- **PANDA** [V-arXiv]: H. Zhang, ..., Y. Lin. arXiv 2606.15052. Intent → topology → substructure-aware sizing → constraint-driven layout. Abstract only.

---

## 3. Learned topology generators

### 3.1 LaMAGIC [V] and LaMAGIC2 [V]
- **Citations:**
  - LaMAGIC: C.-C. Chang, Y. Shen, S. Fan, J. Li, S. Zhang, N. Cao, Y. Chen, X. Zhang. ICML 2024, PMLR 235:6253-6262. arXiv 2407.18269.
  - LaMAGIC2: C.-C. Chang, W.-H. Lin, Y. Shen, Y. Chen, X. Zhang. ICML 2025, PMLR 267:7351-7360. arXiv 2506.10235.
- **Domain:** power converters with 3-5 components, about 120k training circuits, Flan-T5-base (248M) fine-tuned, ngspice verification.
- **Core innovation:** circuit **formulation** studies. Formulations compared: naive, canonical, canonical with duty cycle, adjacency matrix (text), adjacency matrix (float).
  - LaMAGIC reaches up to 96% success at 0.01 tolerance.
  - LaMAGIC2's SFCI formulation brings tokens to O(|V|+|E|) and gives +34% success at 0.01 tolerance.
- **Baselines:** no non-LM generative baseline (search methods are only cited); few-shot GPT-4 fails.
- **Lesson for ANCHOR:** the serialization fed to the LLM matters a great deal.

### 3.2 AnalogGenie [V] and AnalogGenie-Lite [V]
- **Citations:**
  - AnalogGenie: J. Gao, W. Cao, J. Yang, X. Zhang. ICLR 2025. arXiv 2503.00205. github.com/xz-group/AnalogGenie (MIT).
  - AnalogGenie-Lite: J. Gao, W. Cao, X. Zhang. ICML 2025, PMLR 267:18277-18289. github.com/xz-group/AnalogGenie-Lite (MIT).
- **Data:** 3,350 textbook topologies across 11 types, **hand-drawn in an industry tool**; largest has 54 devices.
- **Representation:** device-pin graph → **Eulerian circuit** token sequence, with about 70× augmentation (227k sequences).
- **Model:** 11.8M-parameter GPT; pretraining, then an RLHF-style fine-tune for op-amp FoM.
- **Validity check:** simulator at default sizing (floating/shorted nodes); sizing by GA.
- **Results:** validity 93.2% (fine-tuned) vs CktGNN 67.5%, LaMAGIC 68.2%, AnalogCoder 57.3%; max devices 56-64 vs ≤22.
- **AnalogGenie-Lite:** O(n) device-pin encoding, **frequent-subgraph mining** (motifs collapsed into supernodes; the README says the patterns are hardcoded for their dataset), and Chinese-Postman sequencing. Claims 5.15-71.11× scalability and +23.5-33.6% validity.
- **Relevance:** its subgraph-mining motif library is the same kind of object as ANCHOR's convention library.

### 3.3 CircuitSynth [V] → AutoCircuit-RL [V] → HRL-Topo (UNVERIFIED venue)
- **CircuitSynth:** P. Vijayaraghavan, L. Shi, E. Degan, X. Zhang. IEEE LAD 2024, DOI 10.1109/LAD62341.2024.10691716. Generate-then-refine with valid/invalid data.
- **AutoCircuit-RL:** P. Vijayaraghavan, L. Shi, E. Degan, V. Mukherjee, X. Zhang. ICML 2025 (PMLR 267). arXiv 2506.03122.
  - Power converters; about 100k netlists; Llama-3-8B / MPT-7B.
  - SFT, then **PPO with learned RoBERTa reward models** (validity F1 0.92, efficiency, Vout); final metrics measured with ngspice.
  - Results: about 12% more valid circuits, about 14% higher efficiency, 38% fewer duplicates.
  - **Non-LLM GraphVAE baseline:** 12.8-21.5% vs 58.5-65.5% success at 6-10 components.
- **HRL-Topo:** hierarchical RL with LLM policies. The IBM page lists CICC 2025; the DAC 2026 link is **UNVERIFIED**.

### 3.4 LLM-SPICEMixer (LLM as a GA operator) [V-arXiv]
- **Citation:** S. Uhlich, Y. Gençer, A. Bonetti, A. Venkitaraman, C.-Y. Hsieh, E. Ohbuchi, et al. (Sony). *Spicing up Genetic Netlist Generation with LLMs.* arXiv 2608.23317, "Accepted for MLCAD 2026".
- **Method:** the IGEL operator prompts an LLM with elite circuits for a new SPICE netlist.
  - Mixed with crossover, mutation and pruning at weights 1:1:1:0.5 (about 14% of steps).
  - The **same SPICE reward and selection** applies to all operators: "simulation remains the source of truth".
- **Task:** a transistor-level Iris-classifier circuit.
- **Results:** 9 runs per configuration; median train reward 0.810 vs GA-only 0.747 (+8.4%, permutation test p = 0.0052); test +8.8%.
  - **IGEL-only is clearly worse than the mixture** (0.619 vs 0.689 at an equal LLM-call budget).
  - Qwen3.5-27B is best among the Gemma3 and Qwen3.5 models tried.
- **Takeaway for ANCHOR:** this is the most similar published architecture (LLM proposals inside a verified search). The gain is real but modest, and is shown with seeds and a significance test.

---

## 4. LLM + optimizer for sizing: where the LLM-vs-non-LLM evidence lives

### 4.1 ADO-LLM [V]
- **Citation:** Y. Yin, Y. Wang, B. Xu, P. Li (UCSB). ICCAD 2024, DOI 10.1145/3676536.3676816. arXiv 2406.18770.
- **Method:** each iteration takes 1 LLM proposal (ICL with top-5 evaluated points, CoT, operating-region "design principles") plus 4 GP-BO proposals.
- **Setup:** 2 circuits (two-stage diff amp, hysteresis comparator; 90 nm HSPICE); about 105 sims.
- **Results:**
  - Amp FoM: 3.52 vs GP-BO 1.89 (20 iterations) and 2.10 (80 iterations); **LLM-only 0.20**.
  - Comparator: 0.90 vs -3.38 / -1.42; LLM-only -1.35.
  - LLM zero-shot initialization alone improves BO (1.89 → 2.20).
  - Random ICL demonstrations hurt on the comparator.
- **Caveats:** no seeds or variance; GPT-3.5.
- **Lesson:** the LLM helps as a *component* of the search, not as a replacement for it.

### 4.2 LEDRO [V]
- **Citation:** D. V. Kochar, H. Wang, A. P. Chandrakasan, X. Zhang. ICLAD 2025. arXiv 2411.12930. Repo: github.com/dimplekochar/LEDRO.
- **Method:** the LLM sees the top-5 points, netlist, specs and operating regions, and outputs a **refined search region**; TuRBO samples 100 points per round for 10 rounds.
- **Setup:** 22 op-amps × 4 FinFET nodes.
- **Results:** vs BO-2000, FoM +8-20% (low complexity) and +41-55% (high complexity); 1.2-2.5× fewer steps.
- **Caveats:** baselines are reported as best of 5 runs; no full-benchmark LLM-vs-no-LLM ablation; ADO-LLM replication failed.

### 4.3 AmpAgent [V-arXiv]
- **Citation:** C. Liu, W. Chen, A. Peng, Y. Du, L. Du, J. Yang (NJU). arXiv 2409.14739.
- **Method:** three agents (Literature Analysis with **RAG over Mathpix-converted papers**, Math Reasoning with SymPy pole-zero targets, Device Sizing with ABC/TuRBO on sub-problems); Spectre; GPT-4.
- **Setup:** 7 multi-stage compensated amplifiers.
- **Results:** 1.32-4× fewer iterations and 1.03-6.79× higher success than ABC/TuRBO; FoM 1.63-27.25× over the original papers.
- **Caveats:** netlists were extracted from images manually.

### 4.4 EEsizer [V] (and its NEWCAS'25 precursor [V])
- **Citations:** C. Liu, D. Chitnis (Edinburgh; same group as EEschematic). IEEE TCAS-I 73(6), 2026. NEWCAS'25 version: C. Liu, E. A. Olowe, D. Chitnis.
- **Method:** LLM + simulator + analysis functions in a closed loop, using prompts and CoT with **no external knowledge base**.
- **Setup:** 8 LLMs on 6 basic circuits; the top-3 LLMs then run on a 20-transistor rail-to-rail op-amp at 180 → 90 nm.
- **Results:** o3 meets targets within 20 iterations. NEWCAS: Claude-3.5 reaches up to 60% success.
- **Relevance:** anticipates EEschematic's evaluation style (few circuits, author-judged).

### 4.5 AnaFlow [V]
- **Citation:** M. Ahmadzadeh, K. Chen, G. Gielen (KU Leuven). ICCAD 2025 (arXiv 2511.03697 journal-ref).
- **Multi-agent roles with explicit Reviewer agents:**
  - Circuit Explainer.
  - **Matching Finder** (flags diff pairs and current mirrors).
  - DC Goal Setter.
  - Initial Designer.
  - DC Reviewer ↔ DC Sizer.
  - Specs Reviewer ↔ Reasoning Sizer.
  - Advisor Reviewer ↔ Equipped Sizer (can call BO/RL).
- **Grounding:** every Reviewer is backed by an ngspice simulation (.op/AC/tran), never by LLM opinion alone.
- **Results:**
  - Two op-amps; 9-64 sims vs 1,035-1,808 for the AnaCraft RL baseline.
  - **Wall-clock is similar** (24-29 min vs 14-31 min).
  - No BO baseline, single runs.

### 4.6 TopoSizing [V]
**The most relevant sizing paper for ANCHOR's "functional arrangement" story.**
- **Citation:** Z. Wei, Z. Kong, Y. Wang, D. Z. Pan, X. Tang. IEEE TCAD 2026 (early access), DOI 10.1109/TCAD.2026.3685525. arXiv 2509.14169.
- **Hierarchy built by graph algorithms (deterministic):**
  - Device-net bipartite graph with terminal-role edges.
  - **Module level:** subgraph isomorphism against a template library (diff pair, current mirror, cascode, cascode mirror, class-AB, diode-connected), collapsed into supernodes.
  - **Stage level:** remove capacitor and gate edges to get a current-conduction graph; enumerate VDD → GND paths; merge paths sharing internal nodes into stages.
- **LLM loop:** a GPT-4o agent annotates functions with confidence levels in a **hypothesis-verification-refinement loop**. The checklist is LLM-applied; the paper does not state which checks are code-enforced. Insights become BO initial samples and stagnation-triggered TuRBO trust-region updates.
- **Setup:** 4 circuits in SMIC 55 nm (two-stage OTA, FC-OTA, StrongARM comparator, LDO).
- **Results:**
  - Understanding: 100% classification.
  - **Ablation without the deterministic topology extraction:** classification falls to 100 / 48 / 58 / 59%.
  - **Without the iterative LLM loop:** 100 / 87 / 89 / 86%.
  - Sample efficiency vs TuRBO: 1.4-4.8×. Virtuoso optimizer: 108-400 sims.
  - **2-4× fewer LLM calls than LEDRO and ADO-LLM; LLM calls are reported per run.**
- **Lesson:** deterministic structure extraction carries most of the understanding. The LLM adds 11-14 points on complex circuits and almost nothing on the simple OTA ("gains are smaller because the LLM's interpretation is already accurate").
- **Code:** none.

### 4.7 LLM-USO [V]
- **Citation:** K. Somayaji N. S., P. Li. IEEE TCAD 45(4):1907-1920, 2026, DOI 10.1109/TCAD.2025.3604643.
- **Method:** structured-text **knowledge summaries** of sub-structures, reused across circuits, with a summary-critiquing step and BO-guided suggestion filtering.
- **Claim:** improves transfer optimization. Full text not read.

### 4.8 AutoSizer [V-arXiv]
**Fairest head-to-head found in this survey.**
- **Citation:** X. Yu, D. Torbunov, S. Mandal, Y. Ren (BNL/Northeastern). arXiv 2602.02849. Repo: github.com/yuxi120407/AutoSizer.
- **Benchmark:** AMS-SizingBench, 24 SKY130 circuits.
- **Protocol:**
  - Budget matched at 300 samples, 3 trials.
  - **LEDRO, ADO-LLM and EE-Sizer re-implemented on the same Gemini-2.5-Flash backbone.**
- **Results (FoM / success rate):**

  | Difficulty | GA | BO | ADO-LLM | EE-Sizer | LEDRO | AutoSizer |
  |---|---|---|---|---|---|---|
  | Easy | 4.0 / 93% | 3.2 / 80% | 3.3 / 80% | 4.0 / 100% | 4.1 / 100% | 4.4 / 100% |
  | Medium | 33.6 / 73% | 34.1 / 73% | 31.9 / 80% | 33.3 / 80% | 34.6 / 80% | 36.3 / 100% |
  | Hard | 3.4 / 50% | 3.5 / 50% | 3.5 / 41% | 3.7 / 56% | 3.8 / 80% | 4.5 / 100% |

- **Ablation:** removing the self-reflection outer loop drops success from 100% to 50%.
- **Takeaway:** under matched budgets, **two of three prior LLM methods are roughly level with GA/BO**.

### 4.9 AgenticSizing [V-arXiv]
**Direct evidence on multi-agent specialization.**
- **Citation:** Y. Hao, P. Verma, D. Guo, C. Sestito, M. O'Boyle, C.-S. Bouganis, T. Prodromakis. arXiv 2609.25873 (Sep 2026).
- **Agents:** LLM decomposer (functional roles and substructures from a controlled ontology), planner, role-scoped sizers, knowledge extractor; GPT-5.2.
- **Results:**
  - The largest circuit is a 55-transistor LDO+BGR+FC with 60 variables. AgenticSizing succeeds in 3/5 runs; DE, BO and MA-RL all 0/5.
  - **On the BGR, DE succeeds 5/5 (about 936 sims) vs AgenticSizing 4/5 (about 23 sims).**
- **Ablation on the full LDO** (5 runs each; S0 = no tagging, single agent, no KB; S1-S4 add components):

  | Variant | Success |
  |---|---|
  | S0 (none) | 0% |
  | S1 (+topology tagging) | 40% |
  | S2 (+tagging, multi-agent, no KB) | **0%** |
  | S3 (+tagging, single agent, KB) | 20% |
  | S4 (all) | 60% |

- **Takeaway:** multi-agent specialization *without* grounded knowledge destroys performance. It helps only together with the knowledge base. Wall-clock is about 5 h; several million tokens.

### 4.10 SABLE [V-arXiv]
- **Citation:** X. Li, C. H. Kim (UMN). arXiv 2607.03701.
- **Setup:** an NDA-safe Virtuoso/Maestro/Spectre loop with 28 whitelisted SKILL entry points and six machine-checked stop conditions; 11 LLM checkpoints from one reset state; 16 nm FinFET; PVT sign-off.
- **Results:** LC-VCO 7/11 pass, op-amp 4/11 pass. **Model rankings flip across tasks.** Single seed; no non-LLM baseline.
- **Takeaway:** large run-to-run and model-to-model variance.

### 4.11 Others (brief)
- **Liu et al.**, LLM multi-agent extraction of sizing relationships. arXiv 2506.18424, "Accepted by ISEDA 2025" [V-arXiv; ISEDA pages not checked].
- **LLANA:** G. Chen et al. *LLM-Enhanced BO for Efficient Analog Layout Constraint Generation.* arXiv 2406.05250 [V-arXiv]. Its venue (a CUHK page labels it C241) is UNVERIFIED.
- **RFAmpDesigner:** arXiv 2605.10093 [V-arXiv]. RF LNA sizing, resource-allocation middleware, RAG memory.

---

## 5. Domain LLMs and datasets

### 5.1 AnalogSeeker [V-arXiv]
- **Citation:** Z. Chen, J. Zhuang, J. Shen, X. Ke, X. Yang, M. Zhou, Z. Du, X. Yan, Z. Wu, Z. Xu, J. Huang, L. Shang, X. Zeng, F. Yang (Fudan). arXiv 2508.10409.
  - v1/v2 were titled *AnalogSeeker: An Open-source Foundation Language Model for Analog Circuit Design*.
  - **v3 (Jun 2026) is retitled** *Dataset Construction for Training LLM to Learn Analog Circuit Knowledge*.
- **Data:** 20 textbooks → 7.26M-token corpus → 2,698 "learning nodes". Multi-agent QTSA generation (question, thinking, solution, answer; DeepSeek-R1) gives 15.31k SFT entries (112.65M tokens).
- **Model:** Qwen2.5-32B-Instruct with NSC-SFT (KL-regularized).
- **Results (AMSBench-TQA):** 85.04% (v2; v3 states 84.59%) vs base 69.37%, GPT-4o 73.99%, DeepSeek-V3 84.41%.
  - **CPT adds about 0.4 points** over SFT, which the authors call noise.
  - Downstream Atelier op-amp case: preliminary.
- **Model weights:** huggingface.co/analogllm/analogseeker (research use).
- **Takeaway:** domain fine-tuning brings a mid-size model to frontier level on *textbook QA*. There is no evidence it helps structural or design tasks.

### 5.2 Masala-CHAI [V-arXiv]
- **Citation:** J. Bhandari, V. Bhat, Y. He, H. Rahmani, S. Garg, R. Karri (NYU). arXiv 2411.14299 (v5, Mar 2025).
- **Pipeline:** YOLOv8 (12 classes) → deep-Hough nets with 40-pixel endpoint clustering → GPT-4o structured prompt → **LLM-based** netlist "verification".
- **Data:** about 7,5k textbook schematics; default component values.
- **Results:**
  - GED similarity 100% vs AMSNet on overlap.
  - Fine-tuned GPT-4o inside AnalogCoder raises Pass@1 on its harder tasks (e.g., task 12: 13.3 → 80). The headline +46% aggregation is unclear.
- **Repo (local clone; README dated May 2026) "Pipeline V2":**
  - Agent 1 validates YOLO detections.
  - Agent 2 traces connectivity visually, writes SPICE, runs ngspice.
  - A **Judge** applies criteria C1-C5. Read in `agents_v2/agents/judge_agent.py`:
    - C1 (ngspice success) and C2 (component completeness) are hard deterministic rules.
    - C3 (type match), C4 (topological plausibility: "Be lenient — you cannot verify every wire") and C5 are LLM visual judgments.
    - Pass = C1 ∧ C2 ∧ LLM confidence ≥ 0.8; up to 2 revisions; default judge `gpt-5.2`.
- **Takeaway for ANCHOR:** connectivity correctness is *not* independently verified; the judge is an LLM. ANCHOR's saved-file verification is a clear contrast.

### 5.3 AMSNet [V] / AMSnet 2.0 [V]
- **AMSNet:** LAD 2024. Transistor-level schematic → netlist conversion. The circuit count is inconsistent across papers: 792 (AMSnet 2.0 text) vs 894 (AMSnet-KG).
- **AMSnet 2.0** (ICLAD 2025):
  - Segmentation-based net detection.
  - **2,686 circuits with images, Spectre netlists, OpenAccess digital schematics, and positional information for components and nets.**
  - That makes it a large source of *designer drawings with coordinates*, usable as convention ground truth and for "designer agreement" metrics.
  - Public release status not verified.

---

## 6. Understanding benchmarks (text and multimodal)

| Benchmark | Venue | Size / tasks | Key numbers (self-reported) | Relevance to ANCHOR |
|---|---|---|---|---|
| **CIRCUIT** (Skelic, Xu, Cox, Lu, Yu, Han; MIT/ADI) | arXiv 2502.07980 [V-arXiv] | 510 QA pairs; "unit tests" group variants of one question | GPT-4o 48.04% final answer, **27.45% of unit tests** | LLMs struggle with multi-level reasoning about topology |
| **AMSbench** (Shi, Zhang, Wang, Tao, ..., He) | arXiv 2505.24138 [V-arXiv] | about 8k Qs: Perception (counting, classification, **connection judgment/ID, full netlist from image**), Analysis (incl. **partitioning into building blocks**), Design (68) | Gemini-2.5-Pro: connection judgment 0.85, connection-ID F1 0.88, **netlist NED 0.91** (GPT-4o 1.40); models confuse PMOS/NMOS and pin-to-parent association. Data: huggingface.co/datasets/AMSbench/AMSbench | VLM read-back of our schematics is error-prone; any VLM-reader metric needs calibration |
| **CircuitSense** (Akbari, Gao, ..., Ren, Zhang) | **ICLR 2026** [V] | 8,006 problems; 6 levels (R networks → system blocks); grid-based synthetic schematic generator + Lcapy symbolic labels | Closed models >85% perception (GPT-4o connection ID 94%) but **≤19% symbolic derivation**; open models 68-78% connection ID | Their synthetic grid schematic generator is a cheap source of rendered stimuli |
| **MMCircuitEval** (Zhao, ..., Chen; CUHK) | **ICCAD 2025** [V] | 3,614 QA, digital+analog, front- and back-end | gaps largest in back-end and computation; code github.com/cure-lab/MMCircuitEval | breadth benchmark |
| **Circuit-MLLM** (Deng, Jiang, Huang, Li, Sun, Zhuo; ZJU) | arXiv 2609.15668, "Accepted at ECCV 2026" [V-arXiv] | latent-space path tracing; topology-guided sequencing | +25% average over GPT-5.1; github.com/IC-Yuan/Circuit-MLLM | stronger schematic reader for round-trip tests |
| **MultModLM** (Kulkarni, Dinkarrao; GMU) | arXiv 2606.27666 [V-arXiv] | 99 RTL modules → schematics; rubric + self/cross/blind/human evaluation | **LLM evaluators show near-zero agreement with human raters**; calls for structural/formal checkers | strong citation against LLM-as-judge for schematic quality |
| CircuitReason-1k | arXiv 2608.09374 [V-arXiv] | 1,000 textbook problems, visual → symbolic | — | peripheral |
| OmniSch | arXiv 2604.00270 [V-arXiv] | 1,854 PCB schematics → spatially weighted netlist graphs | — | PCB analog of image → netlist |

---

## 7. Topology and functional-block recognition (LLM, GNN, rules)

| Work | Venue | Method | Result | Notes for ANCHOR |
|---|---|---|---|---|
| **GENIE-ASI** (Pham, Venkitaraman, Hsieh, Bonetti, Uhlich, Leibl, Hofmann, Ohbuchi, Servadei, Schlichtmann, Wille; TUM/Sony) | **MLCAD 2025** [V], arXiv 2508.19393 | Training-free: ICL derives **natural-language identification instructions** from demonstrations, then the LLM **writes Python code** that runs on unseen netlists with no further LLM calls | 300 op-amps (from about 47k ACST/FUBOCO-synthesized), sizes <20 / 20-30 / >30 transistors. Strict cluster F1 (GPT-4.1): HL1 devices 0.97, **HL2 structures (diff pair, mirror, inverter; 18 variants) 0.81**, **HL3 stages and roles (first/second/third stage, feedback, load, bias) 0.31**. Direct prompting: 0.86 / 0.49 / 0.12 | (a) An LLM "compiles" recognizers once, so inference is deterministic and cheap. (b) HL3 (stage and role) recognition, the level ANCHOR's functional arrangement needs, is where LLMs are **weakest**. Code "upon publication": not found |
| **Dăescu, Guzu, Nicolae, Dan** | **AICCONF 2025** [V], DOI 10.1109/AICCONF64766.2025.11064185 | 5 LLMs parse SPICE netlists and identify diff pairs, mirrors and inverter stages on comparators with expert labels | Reliable on simple structures; declines with hierarchy and role differentiation; DeepSeek-R1 best, GPT-4o inconsistent | Same message as GENIE-ASI. Abstract only (OpenAlex) |
| **TopoSizing** | TCAD 2026 [V] | rule library (subgraph isomorphism) + conduction-path stages + LLM hypothesis-verification loop | see §4.6: without rule extraction 48-59%, without LLM loop 86-89% | strongest evidence that **rules carry the hierarchy and the LLM refines roles** |
| **AgenticSizing** decomposer | arXiv 2609.25873 | LLM partitions the netlist into predefined roles using a controlled ontology | tagging lifts success 0 → 40% | role ontology is reusable |
| **AnaFlow** Matching Finder | ICCAD 2025 | LLM flags diff pairs and mirrors for matching | qualitative | matching = ANCHOR's symmetry convention |
| GANA (Kunal et al.) | **DATE 2020** [V], DOI 10.23919/DATE48585.2020.9116329 | GCN for high-level blocks + graph rules for primitives; detects symmetry/matching constraints | OTAs, LNAs, mixers, oscillators, filters; data github.com/kkunal1408/GANA_circuit_data | ALIGN lineage (ANCHOR uses ALIGN `.const.json`) |
| Kunal et al. | **ICCAD 2020** [V], DOI 10.1145/3400302.3415685 | hierarchical multi-axis symmetry by graph algorithms | — | rule baseline for symmetry |
| Chen, Zhu, Liu, Tang, Sun, Pan | **DAC 2021** [V], DOI 10.1109/DAC18074.2021.9586211 | GNN symmetry-constraint extraction | — | learned baseline |
| Xu et al. | **IEEE TCAS-I 71(8), 2024** [V], DOI 10.1109/TCSI.2024.3391187 | edge-augmented graph attention for symmetry constraints | — | learned baseline |
| FUBOCO (Abel, Graeb) | **ACM TODAES 27(6), 2022** [V], DOI 10.1145/3522738 | functional-block composition synthesis of op-amps; the rule-based recognition (ACST, github.com/inga000/acst) is GENIE-ASI's ground truth | — | rule-based HL1-HL3 labels for op-amps |
| DICE (Lee, Wang, Kim, Lee, Lai, Pan) | arXiv 2502.08949 [V-arXiv] | device-level GNN with contrastive pretraining for analog and digital | 3 downstream tasks; claimed repo github.com/brianlsy98/DICE **404** | possible learned encoder for block tagging |

---

## 8. Adjacent: LLM schematic generation (for Topic A cross-reference)

- **EEschematic** (C. Liu, D. Chitnis): ISCAS 2026 [V]. MLLM, 6 few-shot substructures, Visual-CoT placement and wiring. Previously profiled (3 circuits × 10 trials). Code: github.com/eelab-dev/EEschematic.
- **Schemato** (Matsuo et al., Sony): MLCAD 2025 [V]. Fine-tuned LLM → LTspice `.asc`; compile success 76%.
- **CircuitLM** (Hasan, Raiyan, Alvee, Sadik): arXiv 2601.04505, "Accepted at ICLAD 2026" [V-arXiv].
  - NL → CircuitJSON schematic in five stages: component ID, pinout retrieval from an embedding KB, CoT, JSON synthesis, interactive visualization (the README describes SVG drag-and-drop with L/Z/U wire routing).
  - Evaluation: **deterministic ERC with severity classes** plus an LLM meta-judge; 100 prompts × 5 LLMs.
  - Repo: github.com/Khandakar227/CircuitLM (MIT).
- **PCBSchemaGen** (Zou, Han, Nazerian, Zhang, Guo, Huang): arXiv 2602.00510 [V-arXiv].
  - A frozen LLM plus a **deterministic 5-layer verifier**: ERC; pin-role compatibility (32 roles); per-IC templates; **subgraph isomorphism to canonical motifs**; power-domain rules.
  - Refinement by Thompson-sampling bandit; verifier and prompts frozen before held-out evaluation.
  - Gemma-4-31B passes 81.3% of PCBBench; a Circuitron-style prompting baseline collapses on hard designs.
  - Repo: github.com/HZou9/PCBSchemaGen_v2 (MIT; networkx-only verifier).
  - **The closest methodological sibling to ANCHOR's "LLM inside a deterministic verifier" design**, including the "freeze before evaluation" integrity practice.
- **SchGen** (Luo, Ma, Zhang, Qiu): arXiv 2605.30345 [V-arXiv]. Semantic code representation for PCB schematics (relative placement, pin-name wiring); beats larger LLMs on wire connectivity.
- **MultModLM:** see §6. LLM judges of schematic quality do not agree with humans.
- *Not verified (search snippets only):* EDA Bench (ICML 2026), PCBInnoBench (NeurIPS 2026), Cua-Bench KiCad tasks. BiN-EdgePruning (PeerJ CS 2026, DOI 10.7717/peerj-cs.3623 [V]) uses GCN netlist partitioning for PCB reverse-engineering schematic generation.

---

## 9. General evidence on agents, self-correction and LLM-in-search

- **J. Huang, X. Chen, S. Mishra, H. S. Zheng, A. W. Yu, X. Song, D. Zhou.** *Large Language Models Cannot Self-Correct Reasoning Yet.* ICLR 2024 [V] (arXiv 2310.01798). Intrinsic self-correction without external feedback does not help and sometimes hurts.
- **Q. Wang, Z. Wang, Y. Su, H. Tong, Y. Song.** *Rethinking the Bounds of LLM Reasoning: Are Multi-Agent Discussions the Key?* ACL 2024, pp. 6106-6131 [V]. A single agent with strong prompts about matches the best multi-agent discussion; multi-agent wins only without demonstrations.
- **M. Cemri et al.** *Why Do Multi-Agent LLM Systems Fail?* NeurIPS 2025 [V] (arXiv 2503.13657). MAS gains on benchmarks are "often minimal"; 14 failure modes across 7 frameworks.
- **R. Zhang, F. Liu, X. Lin, Z. Wang, Z. Lu, Q. Zhang.** *Understanding the Importance of Evolutionary Search in Automated Heuristic Design with LLMs.* PPSN 2024, LNCS pp. 185-202 [V]. A large benchmark (4 methods × 4 problems × 9 LLMs × 5 runs) argues the *search* component is essential and that prior LLM-EPS progress was poorly justified by weak baselines.

---

## 10. Cross-cutting synthesis

### 10.1 How domain knowledge is injected

| Mechanism | Examples | Evidence of effect |
|---|---|---|
| Prompt tips, one-shot, CoT | AnalogCoder, SPICEPilot, ADO-LLM, EEsizer | AnalogCoder ablation: without one-shot, Pass@1 21.4 → 8.1 |
| Reusable subcircuit / tool library ("skills") | AnalogCoder(-Pro), AnalogXpert | 15 → 20 solved (AnalogCoder); 25 → 20 without library (Pro) |
| Template library (fixed topologies) | ATLAS, AnalogSAGE candidates, TopoSizing module templates | ATLAS: direct prompting fails qualitatively; templates succeed |
| RAG over papers / textbooks | AmpAgent (Mathpix), AaLLM, AnalogSAGE (≈10k ISSCC), RFAmpDesigner | AnalogSAGE: ablation reports search-space change only |
| Knowledge graph | AMSnet-KG (Neo4j, annotations) | no no-KG baseline |
| Self-evolving memory / playbook | AnalogAgent (SEM), AnalogSAGE (4 layers), LLM-USO (summaries + critique), AnaFlow (history) | AnalogAgent: MAS+SEM 50.4 → 92.0 |
| Distilled knowledge base + agents | Atelier, AgenticSizing (4 knowledge views) | AgenticSizing: KB is essential for MAS (0 → 60%) |
| Fine-tuning / SFT / RL | Artisan, LaMAGIC(2), AutoCircuit-RL, AnalogSeeker, Masala-CHAI FT-GPT-4o, AnalogGenie | strong on in-distribution generation and QA; ATLAS reports fine-tuned models fail under distribution shift |
| LLM writes executable recognizers | GENIE-ASI | HL2 F1 0.81 vs direct prompting 0.49 |
| Deterministic structure extraction fed to the LLM | TopoSizing, AgenticSizing tagging | TopoSizing: 48-59% → 100% |

No controlled RAG vs. fine-tuning comparison on the same analog task was found.

### 10.2 Do Designer/Reviewer multi-agent roles help?
- **Positive, when grounded:** AnaFlow (every Reviewer runs a simulation), AnalogAgent (MAS + memory), AgenticSizing (MAS + KB: 20 → 60%), Atelier (claims), Masala-CHAI v2 (Judge = hard ngspice/completeness rules + soft LLM).
- **Negative or neutral:**
  - AgenticSizing: MAS without KB, 40 → **0%**.
  - Wang ACL'24: single agent with strong prompts ≈ MAS.
  - Cemri NeurIPS'25: MAS gains minimal.
  - Huang ICLR'24: no intrinsic self-correction.
  - **MultModLM: LLM judges show about zero agreement with humans on schematics.**
  - Masala-CHAI v2's judge is told to "be lenient" on wiring.
- **Pattern:** "reviewer" value comes from the *tool behind the reviewer* (simulator, rule checker), not from the second LLM persona.

### 10.3 How correctness is verified

| Class | Examples | What is actually guaranteed |
|---|---|---|
| Simulation-functional checks | AnalogCoder (4 checks), AnalogCoder-Pro (5, + waveform MLLM), AnalogAgent (5), AnalogSAGE (exact spec pass), all sizing papers | the circuit simulates and meets metrics; **not** that a drawing matches a netlist |
| Deterministic structural rules | AnalogXpert proofreading, PCBSchemaGen 5-layer verifier, CircuitLM ERC, AnalogSAGE pre-sizing netlist check, SABLE stop conditions | rule-level structure; PCBSchemaGen adds motif isomorphism |
| LLM-as-judge | Masala-CHAI v2 (C3-C5), CircuitLM meta-judge, MultModLM study | unreliable for structure (MultModLM) |
| Human checking | AnalogXpert real set, SPICEPilot fixes, ATLAS testbenches, EEschematic aesthetics | small scale |
| Round-trip / graph equivalence of a saved artifact | (Topic A: Weave round-trip; Masala-CHAI GED vs AMSNet) | — |

**None of the Topic B generation agents independently re-parses a saved schematic file and checks connectivity and parameters against the source netlist.** ANCHOR's saved-file verification (xschem file → re-extracted netlist → netgen) is a genuine differentiator to state explicitly in related work.

### 10.4 Evidence that LLM involvement beats non-LLM baselines

| Paper | Non-LLM baseline | Budget matched? | Seeds | Outcome |
|---|---|---|---|---|
| ADO-LLM (ICCAD'24) | GP-BO | ≈ yes (about 105 sims; also 4× BO) | none | LLM+BO > BO; **LLM-only < BO** |
| LEDRO (ICLAD'25) | TuRBO-1200/2000, RL | partly | best-of-5 for baselines | +8-55% FoM |
| TopoSizing (TCAD'26) | TuRBO, RL, Virtuoso | constraint satisfaction | n/a | 1.4-4.8× fewer samples; gains small on simple OTA |
| AmpAgent (arXiv) | ABC, TuRBO | ? | ? | 1.3-4× fewer iterations |
| Artisan (DAC'24) | optimization-based | ? | ? | up to 50.1× faster (abstract) |
| White-Op (arXiv'26) | GA, BO, RL | ? | 10 trials | **black-box 2.9-11.7× higher FoM**; LLM wins on robustness after mapping |
| AnaFlow (ICCAD'25) | RL (AnaCraft) | no | 1 | far fewer sims, **similar wall-clock** |
| AutoSizer (arXiv'26) | GA, BO, TuRBO | **yes (300)** | 3 | **ADO-LLM, EE-Sizer ≈ GA/BO**; LEDRO, AutoSizer better |
| AgenticSizing (arXiv'26) | DE, BO, MA-RL | time-matched | 5 | **DE beats it on BGR success**; only it solves the 55-T LDO |
| AnalogGenie (ICLR'25) | CktGNN (GNN) | n/a | — | validity 93.2 vs 67.5% |
| AutoCircuit-RL (ICML'25) | GraphVAE | n/a | — | 58-65% vs 13-22% |
| **LLM-SPICEMixer (MLCAD'26)** | **GA without LLM** | **same proposal steps** | **9, p = 0.005** | **+8.4% median; LLM-only operator worse than GA mixture** |
| AnalogXpert (ISEDA'25) | rule proofreader ablation | — | — | rules drive 7 → 40% |
| SABLE (arXiv'26) | none | — | 1 | 4/11 and 7/11 LLMs pass; rankings flip |

**Reading.**
- The literature reliably shows LLM gains when:
  - (i) the LLM supplies **structure or semantics the baseline lacks**: topology roles, operating-region goals, search-space bounds;
  - (ii) the **simulation budget is starved** (tens of sims);
  - (iii) the LLM is a **component inside a search** (initialization, region refinement, a proposal operator), not a replacement for it.
- When budgets are matched and baselines are strong (AutoSizer, LLM-SPICEMixer, Zhang PPSN'24), gains shrink to roughly 0-10%, and LLM-only variants lose.
- Publication bias is evident: no paper reports a net loss for its own method.
- ANCHOR's internal finding ("LLM adds little over strong no-LLM search") is **consistent with the best-controlled studies**, and the paper can say so with citations.

---

## 11. Implications for ANCHOR (actionable)

1. **Positioning sentence for related work.** Every Topic B system generates or sizes circuits. None generates a human-readable drawing with analog conventions *and* independently verifies the saved artifact.
   - EEschematic (ISCAS'26) and Schemato (MLCAD'25) are the only analog netlist → schematic LLM works.
   - CircuitLM and PCBSchemaGen are the PCB/NL-intent analogues.
   - Cite PCBSchemaGen and LLM-SPICEMixer as the methodological siblings: LLM proposals plus a deterministic source of truth.
2. **Where the LLM can earn a measurable effect (U3)**, by analogy with the positive cases:
   - **(a) Stage and role labels (HL3) that rules cannot produce.**
     - TopoSizing shows rules give modules and conduction-path stages, and the LLM refines roles. GENIE-ASI shows the LLM is weakest exactly at HL3 (F1 0.31).
     - The defensible design is TopoSizing-style: rule hierarchy first, then LLM role hypotheses checked by deterministic consistency tests (for example, "the bias block feeds only gates", "the output stage drives the load net").
     - Measure role accuracy against FUBOCO/ACST labels or ALIGN constraints.
   - **(b) Search-budget-starved regimes.**
     - Give CP-SAT LLM arrangements as **solution hints / warm starts**, as in ADO-LLM's LLM initialization and TopoSizing's LLM-guided initial samples.
     - Report **anytime curves** (quality vs wall-clock and vs node budget) on the 100-160-device tail, where exhaustive search is truncated.
     - Most published gains are sample-efficiency gains, not final-quality gains.
   - **(c) A one-time compiled "skill"** (GENIE-ASI pattern): the LLM writes recognizer or convention code for block types missing from the library, cached and run deterministically. The effect is measurable as coverage on unseen block types, at zero per-netlist LLM cost.
   - **(d) Tie-breaking among CP-SAT-equivalent optima** using designer intent (signal-flow direction, input/output sides). Score with designer-agreement metrics (τ-b, mirrored-pair F1), not with crossings.
3. **Do not add an LLM Reviewer/critic persona** unless it calls the deterministic verifier.
   - Supporting citations: AgenticSizing S2 (multi-agent without knowledge drops to 0%), Wang ACL'24, Cemri NeurIPS'25, Huang ICLR'24, and MultModLM (LLM judges show near-zero agreement with humans).
   - If a VLM critic stays in the method, report its agreement with deterministic metrics.
4. **Baselines and statistics reviewers now expect:**
   - Matched-budget strong non-LLM search (AutoSizer protocol; Zhang PPSN'24 critique).
   - At least 3-9 seeds with a permutation or bootstrap test (LLM-SPICEMixer).
   - **LLM calls and tokens per run** (TopoSizing, AgenticSizing).
   - An LLM-only arm, to show the hybrid beats both parts (ADO-LLM, LLM-SPICEMixer).
   - Model-to-model variance across ≥3 backbones (SABLE shows rankings flip).
5. **Scale claim.** Most Topic B benchmarks are small:
   - AnalogCoder tasks: about ≤15 devices.
   - GENIE-ASI "large": >30 transistors.
   - AgenticSizing max: 55 transistors.
   - AnalogGenie max: 54-64 devices.

   ANCHOR's 45 → 160-device curve is above the field's norm. Say so.
6. **Data and gold sources to consider:**
   - AMSnet 2.0: 2,686 circuits with **positional information and OpenAccess schematics**, i.e., real designer drawings, if obtainable.
   - AMSnet-KG local annotations: building blocks and symmetry.
   - AnalogGenie: 3,350 hand-drawn topologies (HF dataset).
   - GENIE-ASI / ACST: labeled op-amp hierarchy.
   - AMSbench: image + netlist pairs on HF.
   - CircuitSense: synthetic grid-schematic generator.
7. **VLM read-back caveat.** AMSbench (netlist NED ≈ 0.9 even for Gemini-2.5-Pro; PMOS/NMOS confusion; pin-to-parent errors) and CircuitSense (connection ID 68-94%) show that VLM readers are noisy. A VLM comprehension battery must report reader error on *reference* drawings (designer or LTspice) as the noise floor.

---

## 12. UNVERIFIED / open items

- Masala-CHAI final venue (arXiv only; v1 title "Auto-SPICE" per the previous survey; not found in Crossref).
- AmpAgent venue (arXiv only).
- CIRCUIT benchmark venue (arXiv plus MIT thesis).
- TOPCELL "DAC 2026" (previous survey claim; not found).
- HRL-Topo venue: CICC 2025 per IBM; the DAC 2026 link is unverified.
- Atelier full-text numbers: paywalled, not read.
- LLANA venue: a CUHK page labels it "C241"; no conference confirmed.
- Code claimed but not reachable on 2026-10-18:
  - AnalogAgent (github.com/artifact-repro/analogagent-artifact → 404).
  - White-Op (github.com/zhchenfdu/whiteop → 404).
  - DICE (github.com/brianlsy98/DICE → 404).
  - GENIE-ASI ("upon publication").
  - Artisan ("will be released").
  - AMSNet / AMSnet-KG datasets (promised).
- AnalogCoder-Pro final TCAD volume and issue (early access only).
- AnalogSeeker accuracy: 85.04% (v2) vs 84.59% (v3).
- AMSNet circuit count: 792 vs 894 (inconsistent across the group's papers).
- Search-snippet-only items, **not cited**: EDA Bench (ICML 2026), PCBInnoBench (NeurIPS 2026), Cua-Bench KiCad, Spice Wizard (TechRxiv), TAM-GT (SoutheastCon 2026).

---

## 13. BibTeX (verified entries only)

```bibtex
@inproceedings{lai2025analogcoder,
  title={AnalogCoder: Analog Circuit Design via Training-Free Code Generation},
  author={Lai, Yao and Lee, Sungyoung and Chen, Guojin and Poddar, Souradip and Hu, Mengkang and Pan, David Z. and Luo, Ping},
  booktitle={Proceedings of the AAAI Conference on Artificial Intelligence},
  volume={39}, number={1}, pages={379--387}, year={2025},
  doi={10.1609/aaai.v39i1.32016}
}
@article{lai2026analogcoderpro,
  title={AnalogCoder-Pro: Unifying Analog Circuit Generation and Optimization via Multi-modal {LLMs}},
  author={Lai, Yao and Poddar, Souradip and Lee, Sungyoung and Chen, Guojin and Hu, Mengkang and Yu, Bei and Luo, Ping and Pan, David Z.},
  journal={IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  year={2026}, note={Early access}, doi={10.1109/TCAD.2026.3673493}
}
@inproceedings{gao2025analoggenie,
  title={AnalogGenie: A Generative Engine for Automatic Discovery of Analog Circuit Topologies},
  author={Gao, Jian and Cao, Weidong and Yang, Junyi and Zhang, Xuan},
  booktitle={International Conference on Learning Representations (ICLR)}, year={2025},
  note={arXiv:2503.00205}
}
@inproceedings{gao2025analoggenielite,
  title={AnalogGenie-Lite: Enhancing Scalability and Precision in Circuit Topology Discovery through Lightweight Graph Modeling},
  author={Gao, Jian and Cao, Weidong and Zhang, Xuan},
  booktitle={Proceedings of the 42nd International Conference on Machine Learning},
  series={PMLR}, volume={267}, pages={18277--18289}, year={2025}
}
@inproceedings{chang2024lamagic,
  title={{LaMAGIC}: Language-Model-based Topology Generation for Analog Integrated Circuits},
  author={Chang, Chen-Chia and Shen, Yikang and Fan, Shaoze and Li, Jing and Zhang, Shun and Cao, Ningyuan and Chen, Yiran and Zhang, Xin},
  booktitle={Proceedings of the 41st International Conference on Machine Learning},
  series={PMLR}, volume={235}, pages={6253--6262}, year={2024}
}
@inproceedings{chang2025lamagic2,
  title={{LaMAGIC2}: Advanced Circuit Formulations for Language Model-Based Analog Topology Generation},
  author={Chang, Chen-Chia and Lin, Wan-Hsuan and Shen, Yikang and Chen, Yiran and Zhang, Xin},
  booktitle={Proceedings of the 42nd International Conference on Machine Learning},
  series={PMLR}, volume={267}, pages={7351--7360}, year={2025}
}
@inproceedings{vijayaraghavan2025autocircuitrl,
  title={{AutoCircuit-RL}: Reinforcement Learning-Driven {LLM} for Automated Circuit Topology Generation},
  author={Vijayaraghavan, Prashanth and Shi, Luyao and Degan, Ehsan and Mukherjee, Vandana and Zhang, Xin},
  booktitle={Proceedings of the 42nd International Conference on Machine Learning},
  series={PMLR}, volume={267}, year={2025}, note={arXiv:2506.03122}
}
@inproceedings{vijayaraghavan2024circuitsynth,
  title={CircuitSynth: Leveraging Large Language Models for Circuit Topology Synthesis},
  author={Vijayaraghavan, Prashanth and Shi, Luyao and Degan, Ehsan and Zhang, Xin},
  booktitle={IEEE LLM Aided Design Workshop (LAD)}, pages={1--6}, year={2024},
  doi={10.1109/LAD62341.2024.10691716}
}
@inproceedings{chen2024artisan,
  title={Artisan: Automated Operational Amplifier Design via Domain-specific Large Language Model},
  author={Chen, Zihao and Huang, Jiangli and Liu, Yiting and Yang, Fan and Shang, Li and Zhou, Dian and Zeng, Xuan},
  booktitle={Proceedings of the 61st ACM/IEEE Design Automation Conference (DAC)}, pages={1--6}, year={2024},
  doi={10.1145/3649329.3655903}
}
@article{shen2026atelier,
  title={Atelier: An Automated Analog Circuit Design Framework via Multiple Large Language Model-Based Agents},
  author={Shen, Jinyi and Chen, Zihao and Zhuang, Ji and Huang, Jiangli and Yang, Fan and Shang, Li and Bi, Zhaori and Yan, Changhao and Zhou, Dian and Zeng, Xuan},
  journal={IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  volume={45}, number={1}, pages={31--44}, year={2026}, doi={10.1109/TCAD.2025.3573228}
}
@misc{liu2024ampagent,
  title={{AmpAgent}: An {LLM}-based Multi-Agent System for Multi-stage Amplifier Schematic Design from Literature for Process and Performance Porting},
  author={Liu, Chengjie and Chen, Weiyu and Peng, Anlan and Du, Yuan and Du, Li and Yang, Jun},
  year={2024}, eprint={2409.14739}, archivePrefix={arXiv}
}
@inproceedings{zhang2025analogxpert,
  title={AnalogXpert: Automating Analog Topology Synthesis by Incorporating Circuit Design Expertise into Large Language Models},
  author={Zhang, Haoyi and Sun, Shizhao and Lin, Yibo and Wang, Runsheng and Bian, Jiang},
  booktitle={International Symposium of Electronics Design Automation (ISEDA)}, pages={772--777}, year={2025},
  doi={10.1109/ISEDA65950.2025.11100627}
}
@inproceedings{kochar2025ledro,
  title={{LEDRO}: {LLM}-Enhanced Design Space Reduction and Optimization for Analog Circuits},
  author={Kochar, Dimple Vijay and Wang, Hanrui and Chandrakasan, Anantha P. and Zhang, Xin},
  booktitle={IEEE International Conference on LLM-Aided Design (ICLAD)}, pages={141--148}, year={2025},
  doi={10.1109/ICLAD65226.2025.00011}
}
@inproceedings{yin2024adollm,
  title={{ADO-LLM}: Analog Design Bayesian Optimization with In-Context Learning of Large Language Models},
  author={Yin, Yuxuan and Wang, Yu and Xu, Boxun and Li, Peng},
  booktitle={Proceedings of the 43rd IEEE/ACM International Conference on Computer-Aided Design (ICCAD)}, pages={1--9}, year={2024},
  doi={10.1145/3676536.3676816}
}
@misc{skelic2025circuit,
  title={{CIRCUIT}: A Benchmark for Circuit Interpretation and Reasoning Capabilities of {LLMs}},
  author={Skelic, Lejla and Xu, Yan and Cox, Matthew and Lu, Wenjie and Yu, Tao and Han, Ruonan},
  year={2025}, eprint={2502.07980}, archivePrefix={arXiv}
}
@inproceedings{vungarala2024spicepilot,
  title={{SPICEPilot}: Navigating {SPICE} Code Generation and Simulation with {AI} Guidance},
  author={Vungarala, Deepak and Alam, Sakila and Ghosh, Arnob and Angizi, Shaahin},
  booktitle={IEEE International Conference on Rebooting Computing (ICRC)}, pages={1--6}, year={2024},
  doi={10.1109/ICRC64395.2024.10937006}
}
@misc{chen2025analogseeker,
  title={{AnalogSeeker}: An Open-source Foundation Language Model for Analog Circuit Design},
  author={Chen, Zihao and Zhuang, Ji and Shen, Jinyi and Ke, Xiaoyue and Yang, Xinyi and Zhou, Mingjie and Du, Zhuoyao and Yan, Xu and Wu, Zhouyang and Xu, Zhenyu and Huang, Jiangli and Shang, Li and Zeng, Xuan and Yang, Fan},
  year={2025}, eprint={2508.10409}, archivePrefix={arXiv},
  note={v3 (2026) retitled ``Dataset Construction for Training LLM to Learn Analog Circuit Knowledge''}
}
@article{liu2026eesizer,
  title={{EEsizer}: {LLM}-Based {AI} Agent for Sizing of Analog and Mixed Signal Circuit},
  author={Liu, Chang and Chitnis, Danial},
  journal={IEEE Transactions on Circuits and Systems I: Regular Papers},
  volume={73}, number={6}, pages={3825--3834}, year={2026}, doi={10.1109/TCSI.2025.3646359}
}
@inproceedings{liu2025llmsizingagent,
  title={{LLM}-Based {AI} Agent for Sizing of Analog and Mixed Signal Circuit},
  author={Liu, Chang and Olowe, Emmanuel A. and Chitnis, Danial},
  booktitle={IEEE Interregional NEWCAS Conference (NEWCAS)}, pages={90--94}, year={2025},
  doi={10.1109/NEWCAS64648.2025.11107079}
}
@misc{bhandari2024masalachai,
  title={Masala-{CHAI}: A Large-Scale {SPICE} Netlist Dataset for Analog Circuits by Harnessing {AI}},
  author={Bhandari, Jitendra and Bhat, Vineet and He, Yuheng and Rahmani, Hamed and Garg, Siddharth and Karri, Ramesh},
  year={2024}, eprint={2411.14299}, archivePrefix={arXiv}
}
@inproceedings{tao2024amsnet,
  title={{AMSNet}: Netlist Dataset for {AMS} Circuits},
  author={Tao, Zhuofu and Shi, Yichen and Huo, Yiru and Ye, Rui and Li, Zonghang and Huang, Li and Wu, Chen and Bai, Na and Yu, Zhiping and Lin, Ting-Jung and He, Lei},
  booktitle={IEEE LLM Aided Design Workshop (LAD)}, pages={1--5}, year={2024},
  doi={10.1109/LAD62341.2024.10691781}
}
@article{shi2025amsnetkg,
  title={{AMSnet-KG}: A Netlist Dataset for {LLM}-based {AMS} Circuit Auto-design Using Knowledge Graph {RAG}},
  author={Shi, Yichen and Tao, Zhuofu and Gao, Yuhao and Zhou, Tianjia and Chang, Cheng and Wang, Yaxin and Chen, Bingyu and Zhang, Genhao and Liu, Alvin and Yu, Zhiping and Lin, Ting-Jung and He, Lei},
  journal={ACM Transactions on Design Automation of Electronic Systems},
  volume={30}, number={6}, pages={1--37}, year={2025}, doi={10.1145/3736166}
}
@inproceedings{shi2025amsnet2,
  title={{AMSnet} 2.0: A Large {AMS} Database with {AI} Segmentation for Net Detection},
  author={Shi, Yichen and Tao, Zhuofu and Gao, Yuhao and Huang, Li and Wang, Hongyang and Yu, Zhiping and Lin, Ting-Jung and He, Lei},
  booktitle={IEEE International Conference on LLM-Aided Design (ICLAD)}, pages={242--248}, year={2025},
  doi={10.1109/ICLAD65226.2025.00014}
}
@misc{shi2025amsbench,
  title={{AMSbench}: A Comprehensive Benchmark for Evaluating {MLLM} Capabilities in {AMS} Circuits},
  author={Shi, Yichen and Zhang, Ze and Wang, Hongyang and Tao, Zhuofu and Li, Zhongyi and Chen, Bingyu and Wang, Yaxin and Huang, Zhen and Liu, Xuhua and Chen, Quan and Yu, Zhiping and Lin, Ting-Jung and He, Lei},
  year={2025}, eprint={2505.24138}, archivePrefix={arXiv}
}
@inproceedings{akbari2026circuitsense,
  title={{CircuitSense}: A Hierarchical {MLLM} Benchmark Bridging Visual Comprehension and Symbolic Reasoning in Engineering Design Process},
  author={Akbari, Arman and Gao, Jian and Zou, Yifei and Yang, Mei and Duan, Jinru and Torbunov, Dmitrii and Wang, Yanzhi and Ren, Yihui and Zhang, Xuan},
  booktitle={International Conference on Learning Representations (ICLR)}, year={2026}
}
@inproceedings{zhao2025mmcircuiteval,
  title={{MMCircuitEval}: A Comprehensive Multimodal Circuit-Focused Benchmark for Evaluating {LLMs}},
  author={Zhao, Chenchen and Shi, Zhengyuan and Wen, Xiangyu and Liu, Chengjie and Liu, Yi and Zhou, Yunhao and others},
  booktitle={IEEE/ACM International Conference on Computer-Aided Design (ICCAD)}, pages={1--9}, year={2025},
  doi={10.1109/ICCAD66269.2025.11240653}
}
@misc{deng2026circuitmllm,
  title={{Circuit-MLLM}: Topological Logic-Guided Latent-Space Visual Reasoning for Circuit Schematic Understanding},
  author={Deng, Jinyuan and Jiang, Yuqi and Huang, Wenjing and Li, Xin and Sun, Qi and Zhuo, Cheng},
  year={2026}, eprint={2609.15668}, archivePrefix={arXiv}, note={Accepted at ECCV 2026 (per arXiv comment)}
}
@inproceedings{pham2025genieasi,
  title={{GENIE-ASI}: Generative Instruction and Executable Code for Analog Subcircuit Identification},
  author={Pham, Phuoc and Venkitaraman, Arun and Hsieh, Chia-Yu and Bonetti, Andrea and Uhlich, Stefan and Leibl, Markus and Hofmann, Simon and Ohbuchi, Eisaku and Servadei, Lorenzo and Schlichtmann, Ulf and Wille, Robert},
  booktitle={ACM/IEEE 7th Symposium on Machine Learning for CAD (MLCAD)}, year={2025},
  doi={10.1109/MLCAD65511.2025.11189126}
}
@inproceedings{daescu2025assessing,
  title={Assessing the Capabilities of Large Language Models to Comprehend Analog Integrated Circuits via Netlist Analysis},
  author={D{\u{a}}escu, Andrei and Guzu, Alexandru and Nicolae, Georgian and Dan, Claudius},
  booktitle={3rd Cognitive Models and Artificial Intelligence Conference (AICCONF)}, pages={1--7}, year={2025},
  doi={10.1109/AICCONF64766.2025.11064185}
}
@article{wei2026toposizing,
  title={{TopoSizing}: An {LLM}-aided Framework of Topology-based Understanding and Sizing for {AMS} Circuits},
  author={Wei, Ziming and Kong, Zichen and Wang, Yuan and Pan, David Z. and Tang, Xiyuan},
  journal={IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  year={2026}, note={Early access}, doi={10.1109/TCAD.2026.3685525}
}
@misc{bao2026analogagent,
  title={{AnalogAgent}: Self-Improving Analog Circuit Design Automation with {LLM} Agents},
  author={Bao, Zhixuan and Lin, Zhuoyi and Wang, Jiageng and Hu, Jinhai and Gao, Yuan and Wu, Yaoxin and Li, Xiaoli and Xu, Xun},
  year={2026}, eprint={2603.23910}, archivePrefix={arXiv}
}
@misc{wang2025analogsage,
  title={{AnalogSAGE}: Self-evolving Analog Design Multi-Agents with Stratified Memory and Grounded Experience},
  author={Wang, Zining and Gao, Jian and Fu, Weimin and Guo, Xiaolong and Zhang, Xuan},
  year={2025}, eprint={2512.22435}, archivePrefix={arXiv}
}
@inproceedings{ahmadzadeh2025anaflow,
  title={{AnaFlow}: Agentic {LLM}-based Workflow for Reasoning-Driven Explainable and Sample-Efficient Analog Circuit Sizing},
  author={Ahmadzadeh, Mohsen and Chen, Kaichang and Gielen, Georges},
  booktitle={IEEE/ACM International Conference on Computer-Aided Design (ICCAD)}, year={2025},
  note={arXiv:2511.03697}
}
@article{somayaji2026llmuso,
  title={{LLM-USO}: Large Language Model-Based Universal Sizing Optimizer},
  author={Somayaji N. S., Karthik and Li, Peng},
  journal={IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  volume={45}, number={4}, pages={1907--1920}, year={2026}, doi={10.1109/TCAD.2025.3604643}
}
@misc{yu2026autosizer,
  title={{AutoSizer}: Automatic Sizing of Analog and Mixed-Signal Circuits via Large Language Model ({LLM}) Agents},
  author={Yu, Xi and Torbunov, Dmitrii and Mandal, Soumyajit and Ren, Yihui},
  year={2026}, eprint={2602.02849}, archivePrefix={arXiv}
}
@misc{hao2026agenticsizing,
  title={{AgenticSizing}: A Large Language Model-based Multi-Agent Framework for Analog Circuit Sizing},
  author={Hao, Yijia and Verma, Pratibha and Guo, Dongxu and Sestito, Cristian and O'Boyle, Michael and Bouganis, Christos-Savvas and Prodromakis, Themis},
  year={2026}, eprint={2609.25873}, archivePrefix={arXiv}
}
@misc{li2026sable,
  title={{SABLE}: An {NDA}-Safe Closed-Loop {LLM} Framework for Analog Circuit Optimization in Industrial {EDA} Flows},
  author={Li, Xunqi and Kim, Chris H.},
  year={2026}, eprint={2607.03701}, archivePrefix={arXiv}
}
@misc{chen2026whiteop,
  title={{LLM}-Assisted Op-Amp Behavioral-Level Design via Agentic Human-Mimicking Reasoning},
  author={Chen, Zihao and Sun, Ziyi and Wang, Jiayin and Zhuang, Ji and Shen, Jinyi and Ke, Xiaoyue and Shang, Li and Zeng, Xuan and Yang, Fan},
  year={2026}, eprint={2601.21321}, archivePrefix={arXiv}
}
@misc{kochar2026atlas,
  title={Towards Reliable {AI}-Assisted Analog Design: Template-Constrained {LLM} Agents for {SAR ADC} Generation},
  author={Kochar, Dimple Vijay and Lee, Hae-Seung and Chandrakasan, Anantha P.},
  year={2026}, eprint={2607.14165}, archivePrefix={arXiv}
}
@misc{habib2026aallm,
  title={{AaLLM}: An End-to-End Analog Circuit Design Framework from Topology Generation to Sizing Using Large Language Models},
  author={Habib, Mohammed Ayman and Hart, Rylan and Fayazi, Morteza},
  year={2026}, eprint={2608.13472}, archivePrefix={arXiv}
}
@misc{uhlich2026spicemixer,
  title={Spicing up Genetic Netlist Generation with {LLMs}},
  author={Uhlich, Stefan and Gen{\c{c}}er, Ya{\u{g}}{\i}z and Bonetti, Andrea and Venkitaraman, Arun and Hsieh, Chia-Yu and Ohbuchi, Eisaku and others},
  year={2026}, eprint={2608.23317}, archivePrefix={arXiv}, note={Accepted for MLCAD 2026 (per arXiv comment)}
}
@inproceedings{liu2026eeschematic,
  title={{EEschematic}: Multimodal-{LLM} Based {AI} Agent for Schematic Generation of Analog Circuit},
  author={Liu, Chang and Chitnis, Danial},
  booktitle={IEEE International Symposium on Circuits and Systems (ISCAS)}, pages={822--826}, year={2026},
  doi={10.1109/ISCAS66217.2026.11562002}
}
@inproceedings{matsuo2025schemato,
  title={Schemato -- An {LLM} for Netlist-to-Schematic Conversion},
  author={Matsuo, Ryoga and Uhlich, Stefan and Venkitaraman, Arun and Bonetti, Andrea and Hsieh, Chia-Yu and Momeni, Ali and Mauch, Lukas and Capone, Augusto and Ohbuchi, Eisaku and Servadei, Lorenzo},
  booktitle={ACM/IEEE 7th Symposium on Machine Learning for CAD (MLCAD)}, pages={1--7}, year={2025},
  doi={10.1109/MLCAD65511.2025.11189059}
}
@misc{hasan2026circuitlm,
  title={{CircuitLM}: A Multi-Agent {LLM}-Aided Design Framework for Generating Circuit Schematics from Natural Language Prompts},
  author={Al Hasan, Khandakar Shakib and Raiyan, Syed Rifat and Alvee, Hasin Mahtab and Sadik, Wahid},
  year={2026}, eprint={2601.04505}, archivePrefix={arXiv}, note={Accepted at ICLAD 2026 (per arXiv comment)}
}
@misc{zou2026pcbschemagen,
  title={{PCBSchemaGen}: Reward-Guided {LLM} Code Synthesis for Printed Circuit Boards ({PCB}) Schematic Design with Structured Verification},
  author={Zou, Huanghaohe and Han, Peng and Nazerian, Emad and Zhang, Mafu and Guo, Zhicheng and Huang, Alex Q.},
  year={2026}, eprint={2602.00510}, archivePrefix={arXiv}
}
@misc{luo2026schgen,
  title={{SchGen}: {PCB} Schematic Generation with Semantic-Grounded Code Representations},
  author={Luo, Qinpei and Ma, Ruichun and Zhang, Xinyu and Qiu, Lili},
  year={2026}, eprint={2605.30345}, archivePrefix={arXiv}
}
@misc{kulkarni2026multmodlm,
  title={{MultModLM}: A multi-modal benchmark for Large-Language Model based hardware schematic generation},
  author={Kulkarni, Dhruv and Dinkarrao, Sai Manoj Pudukotai},
  year={2026}, eprint={2606.27666}, archivePrefix={arXiv}
}
@inproceedings{kunal2020gana,
  title={{GANA}: Graph Convolutional Network Based Automated Netlist Annotation for Analog Circuits},
  author={Kunal, Kishor and Dhar, Tonmoy and Madhusudan, Meghna and Poojary, Jitesh and Sharma, Arvind and Xu, Wenbin and Burns, Steven M. and Hu, Jiang and Harjani, Ramesh and Sapatnekar, Sachin S.},
  booktitle={Design, Automation \& Test in Europe Conference (DATE)}, pages={55--60}, year={2020},
  doi={10.23919/DATE48585.2020.9116329}
}
@inproceedings{kunal2020symmetry,
  title={A General Approach for Identifying Hierarchical Symmetry Constraints for Analog Circuit Layout},
  author={Kunal, Kishor and Poojary, Jitesh and Dhar, Tonmoy and Madhusudan, Meghna and Harjani, Ramesh and Sapatnekar, Sachin S.},
  booktitle={Proceedings of the 39th International Conference on Computer-Aided Design (ICCAD)}, pages={1--8}, year={2020},
  doi={10.1145/3400302.3415685}
}
@inproceedings{chen2021symmetry,
  title={Universal Symmetry Constraint Extraction for Analog and Mixed-Signal Circuits with Graph Neural Networks},
  author={Chen, Hao and Zhu, Keren and Liu, Mingjie and Tang, Xiyuan and Sun, Nan and Pan, David Z.},
  booktitle={58th ACM/IEEE Design Automation Conference (DAC)}, pages={1243--1248}, year={2021},
  doi={10.1109/DAC18074.2021.9586211}
}
@article{xu2024gatsymmetry,
  title={Graph Attention-Based Symmetry Constraint Extraction for Analog Circuits},
  author={Xu, Qi and Wang, Lijie and Wang, Jing and Cheng, Lin and Chen, Song and Kang, Yi},
  journal={IEEE Transactions on Circuits and Systems I: Regular Papers},
  volume={71}, number={8}, pages={3754--3763}, year={2024}, doi={10.1109/TCSI.2024.3391187}
}
@article{abel2022fuboco,
  title={{FUBOCO}: Structure Synthesis of Basic Op-Amps by {FU}nctional {B}l{O}ck {CO}mposition},
  author={Abel, Inga and Graeb, Helmut},
  journal={ACM Transactions on Design Automation of Electronic Systems},
  volume={27}, number={6}, pages={1--27}, year={2022}, doi={10.1145/3522738}
}
@misc{lee2025dice,
  title={{DICE}: Device-level Integrated Circuits Encoder with Graph Contrastive Pretraining},
  author={Lee, Sungyoung and Wang, Ziyi and Kim, Seunggeun and Lee, Taekyun and Lai, Yao and Pan, David Z.},
  year={2025}, eprint={2502.08949}, archivePrefix={arXiv}
}
@article{liu2025layoutcopilot,
  title={{LayoutCopilot}: An {LLM}-Powered Multiagent Collaborative Framework for Interactive Analog Layout Design},
  author={Liu, Bingyang and Zhang, Haoyi and Gao, Xiaohan and Kong, Zichen and Tang, Xiyuan and Lin, Yibo and Wang, Runsheng and Huang, Ru},
  journal={IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  volume={44}, number={8}, pages={3126--3139}, year={2025}, doi={10.1109/TCAD.2025.3529805}
}
@misc{chen2024llana,
  title={{LLM}-Enhanced {B}ayesian Optimization for Efficient Analog Layout Constraint Generation},
  author={Chen, Guojin and Zhu, Keren and Kim, Seunggeun and Zhu, Hanqing and Lai, Yao and Yu, Bei and Pan, David Z.},
  year={2024}, eprint={2406.05250}, archivePrefix={arXiv}
}
@misc{liu2025sizingrelations,
  title={A Large Language Model-based Multi-Agent Framework for Analog Circuits' Sizing Relationships Extraction},
  author={Liu, Chengjie and Chen, Weiyu and Xu, Huiyao and Du, Yuan and Yang, Jun and Du, Li},
  year={2025}, eprint={2506.18424}, archivePrefix={arXiv}, note={Accepted by ISEDA 2025 (per arXiv comment)}
}
@misc{liu2026layoutrefine,
  title={Simulation-Aware In-Context Policy Improvement for {LLM}-Aided Analog Layout Refinement},
  author={Liu, Bingyang and Wei, Ziming and Gao, Xiaohan and Pan, David Z.},
  year={2026}, eprint={2608.13767}, archivePrefix={arXiv}, note={To appear in ICLAD 2026 (per arXiv comment)}
}
@misc{zhang2026panda,
  title={{PANDA}: An {LLM}-Enhanced Performance-Driven Analog Design Framework Bridging Design Intent and Layout Generation},
  author={Zhang, Haoyi and Fan, Weijian and Gao, Xiaohan and Liu, Bingyang and Wang, Runsheng and Lin, Yibo},
  year={2026}, eprint={2606.15052}, archivePrefix={arXiv}
}
@misc{qin2026analogmaster,
  title={{AnalogMaster}: Large Language Model-based Automated Analog {IC} Design Framework from Image to Layout},
  author={Qin, Xian Rong and Zhang, Yong and Hu, Ying and Su, Tao and Jia, Bo-Wen and Xu, Ning},
  year={2026}, eprint={2604.20916}, archivePrefix={arXiv}
}
@misc{liu2026agenticeda,
  title={Agentic Electronic Design Automation: A Handoff Perspective},
  author={Liu, Jiawei and Han, Peiyi and Lu, Yuntao and Zheng, Su and Yan, Fengyu and Yu, Bei},
  year={2026}, eprint={2606.19795}, archivePrefix={arXiv}
}
@inproceedings{huang2024selfcorrect,
  title={Large Language Models Cannot Self-Correct Reasoning Yet},
  author={Huang, Jie and Chen, Xinyun and Mishra, Swaroop and Zheng, Huaixiu Steven and Yu, Adams Wei and Song, Xinying and Zhou, Denny},
  booktitle={International Conference on Learning Representations (ICLR)}, year={2024}
}
@inproceedings{wang2024rethinking,
  title={Rethinking the Bounds of {LLM} Reasoning: Are Multi-Agent Discussions the Key?},
  author={Wang, Qineng and Wang, Zihao and Su, Ying and Tong, Hanghang and Song, Yangqiu},
  booktitle={Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (ACL)}, pages={6106--6131}, year={2024},
  doi={10.18653/v1/2024.acl-long.331}
}
@inproceedings{cemri2025mas,
  title={Why Do Multi-Agent {LLM} Systems Fail?},
  author={Cemri, Mert and Pan, Melissa Z. and Yang, Shuyi and Agrawal, Lakshya A. and Chopra, Bhavya and Tiwari, Rishabh and Keutzer, Kurt and Parameswaran, Aditya and Klein, Dan and Ramchandran, Kannan and Zaharia, Matei and Gonzalez, Joseph E.},
  booktitle={Advances in Neural Information Processing Systems (NeurIPS)}, year={2025},
  doi={10.52202/085713-4082}
}
@inproceedings{zhang2024evosearch,
  title={Understanding the Importance of Evolutionary Search in Automated Heuristic Design with Large Language Models},
  author={Zhang, Rui and Liu, Fei and Lin, Xi and Wang, Zhenkun and Lu, Zhichao and Zhang, Qingfu},
  booktitle={Parallel Problem Solving from Nature (PPSN XVIII)}, series={LNCS}, pages={185--202}, year={2024},
  doi={10.1007/978-3-031-70068-2_12}
}
```
