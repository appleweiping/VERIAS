# Round 8 target: a top-venue paper that beats AMSchem (written 2026-11-22)

The user asked for this. AMSchem (arXiv:2611.12333, 9 Nov 2026) is the direct competitor. The project now aims at a
paper of at least AMSchem's quality and scale, with the framework at state of the art. This file defines that bar,
measures our gap to it, and revises the goal and the plan. Sources: the AMSchem arXiv HTML and the project page
www.amschem.com/page, read 2026-11-22. No AMSchem code is released, and the benchmark page needs JavaScript (not yet
downloaded).

## 1. What AMSchem is

**Task.** An AMS netlist goes in. A schematic comes out, rendered from their own intermediate format, SchematicIR:
symbols, coordinates, terminal anchors, Manhattan wires and labels. No schematic editor is involved and no editable
editor file is produced.

**Method.** Training-free and verifier-guided, in three stages.
1. **DrawingIntent.**
   - Building-block matching: VF3 subgraph monomorphism over an 18-entry hand-written library of mirrors, cascode
     mirrors, differential pairs with tails, common-source pairs and cascode pairs.
   - An LLM writes a coordinate-free plan (a prototype plus drawing principles), and an LLM refines it.
2. **SchematicIR.**
   - An LLM grounds the geometry.
   - A deterministic validator reports the net, short, overlap and rule errors.
   - A bounded LLM repair is accepted only when no error is left and connectivity is preserved.
3. **Visual feedback.**
   - The schematic is rendered, and risk regions are proposed: building-block regions, patches and high-degree
     nets.
   - A visual model critiques the image crops, and a bounded refinement is re-validated.
   - Backbones: gpt-5.5, gemini-3.1-pro and claude-opus-4-8. The mean cost is 153k tokens per case.

**Benchmark: AMSchem-Bench, 64 circuits of 12 types.**
- 40 AMSNet 2.0 circuits with expert reference schematics, used for schematic evaluation. Tiers by device count:
  Easy ≤ 9, Medium 10–19, Hard ≥ 20. The split appears to be 13 / 20 / 7.
- 24 AnalogCoder circuits, used for a downstream design-debugging experiment.

**Baselines.**
- Direct-IR and Direct-IR with few-shot examples, for each backbone.
- Weave.
- EESchematic, reproduced by the authors with no valid outputs.
- Schemato is excluded because no implementation is public.

**Metrics.**
- Valid %: a binary result over six checks — connectivity, schema, legal references, wiring rules, renders, and no
  wire through an unrelated device body.
- R_overlap: wires through unrelated device bodies.
- Reference similarity, with invalid outputs scored 0:
  - S_cross and S_bend = 1 − |x − x*| / max(1, x, x*);
  - S_rel = agreement of the left/right/above/below relation over matched instance pairs;
  - S_orient = agreement of rotation and mirroring.
- MOS: 15 engineers, blinded, a 1–5 scale with anchors, 40 cases.
- Token cost.

**Experiments.**
- **Main comparison.** Valid by tier and MOS.
  - Best: gemini 100 / 90 / 71.4 valid, MOS 4.13.
  - claude-opus-4-8: 76.9 / 30 / 14.3, MOS 3.43.
  - Weave: 69.2 / 60 / 28.6, MOS 1.15.
- **Stage ablation.** Valid 32.5 → 32.5 → 80.0 → 85.0. Visual feedback lowers R_overlap by 47%.
- **DrawingIntent sub-component ablation.** 72.5 → 85.0.
- **Mechanism diagnostic.** Precision, recall and F1 of each risk-region source against expert annotation.
- **Token breakdown.**
- **Downstream.** In the AnalogCoder loop, 107/120 solved alone and 120/120 with AMSchem.
- **A case study.**

**Not in AMSchem:**
- an editable editor file;
- verification by an editor's own netlister;
- hierarchy, which they list as future work;
- parameters;
- a benchmark beyond 40 circuits;
- reference noise;
- leakage control;
- a scaling study;
- run-to-run variance;
- a failure analysis;
- runtime or dollar cost.

Their validity on Hard circuits is 14–71%.

## 2. The bar for our paper (what "same or higher quality" requires)

### Benchmarks: 3, of different provenance
| # | Benchmark | Role | Quality requirement |
|---|---|---|---|
| B1 | AMSchem-Bench-40 (AMSNet 2.0, with expert references) | head-to-head on the competitor's own data and metrics | the exact 40 circuits; our netlist import checked against their netlists; scored with their metric definitions |
| B2 | Our multi-source official-drawing benchmark (`data/r7_bench`; test_llm 573 of 2,196 test pairs; 5 sources: AnalogGenie, AnalogRetriever, Image2Net, AMSNet, CircuitThink) | fidelity at scale, by source / type / tier | already met: correspondence verified, family-level split, near-duplicate hold-out, pre-registered subsets, reference-noise ceiling |
| B3 | Real designs, reference-free (ALIGN examples up to 71 devices, hierarchical designs, and the 978-device stress case) | scaling, hierarchy, robustness | the full ALIGN set, deterministic; MOS on a sample |

### External baselines: at least 5 published or established methods, run under one gate and one evaluation
1. **AMSchem**, the state of the art to beat. We re-implement it from the paper, as we did EEschematic, with the same
   backbone as ours (Claude Opus 5.5). We also quote their reported numbers on B1.
2. **EEschematic**, re-implemented. Done.
3. **Weave**, through its official CLI. This needs the user's permission to run its Node.js code.
4. **LLM-direct**: editor scripting, the Analog-Schematic-Synthesis-with-Claude approach. We run it with and
   without few-shot examples, which is AMSchem's Direct-IR / few-shot pair.
5. **ELK** layered layout.

Also reported: our rules engine and the prior engine, as engineering references, and the oracle plan as the
engine's ceiling, as a diagnostic.

### Components: 4, each of which must
- show a significant gain in its own ablation;
- have a mechanism diagnostic, as AMSchem's Table V does;
- be used by at least one other component.

Neutral parts are removed, not kept.

| # | Component | Novel against AMSchem | Ablation | Mechanism diagnostic |
|---|---|---|---|---|
| K1 | **Mined drawing conventions**: house rules with dev-measured rates, the learned layout prior and retrieval of official exemplars, all mined from about 2.4k professional drawings | data-driven, against an 18-block hand library | -norules (-0.037, significant on dev), -noex (-0.032) | rule adherence against official rates; exemplar similarity bins |
| K2 | **Editor-native draft + intent lifting + exact realisation**: Claude writes the xschem script, its layout intent becomes a constraint plan, CP-SAT realises it | the LLM states intent and the solver guarantees legal, readable geometry; the oracle plan reaches DF-X 0.94, so the engine is not the bottleneck | -norealise (draft only); no draft (plan JSON only) | how much of the intent survives realisation (adherence read-back); oracle gap |
| K3 | **Certified look→fix in the real editor**: render from the saved file, structured findings, plan ops or script edits, then save / reopen / netlist / verify again | the editor is the verifier, not our own IR checker | no look→fix | finding precision and recall against the official drawing; fix success rate |
| K4 | **Reference-free selection** among certified candidates | — | -nosel | selection regret against oracle selection |

Removed, by the component rule:
- the analysis-brief text: neutral, +0.003, `results/r7/brief_verdict/`;
- exemplar copy C: +0.000 under the learned policy, and redundant with K1 retrieval.

Kept only if they pass on the merged engine; otherwise folded into K2 or dropped:
- the prior hints: -0.003, neutral;
- W_ARRANGEMENT: n.s.;
- B′ and R4: they fail readability non-inferiority.

### Metrics: 5 families, a superset of AMSchem's
1. **Certified validity.**
   - xschem save, reopen and netlist; a name-bound compare plus isomorphism, parameters and hierarchy.
   - Also AMSchem's Valid criteria, including no wire through an unrelated device body.
   - R_overlap. (To implement.)
2. **Structural fidelity to the official drawing.**
   - DF-X v2 and its 8 terms, with the reference-noise ceiling.
   - AMSchem's S_rel, S_orient, S_cross and S_bend, exactly as their Eq. 15–16. (To implement.)
3. **Reference-free readability.** Crossings, bends, R_overlap, text collisions, area and utilisation, symmetry.
4. **Human judgement.**
   - MOS with AMSchem's anchors: blinded and randomised, at least 10 (ideally 15) engineers, the official drawing as
     an anchor.
   - Pairwise preference against the official drawing.
   - A VLM judge reported only with its measured agreement with the human ratings.
5. **Cost.** Calls, input and output tokens, model and wall time, notional cost, matched-budget accounting.

### Experiments beyond the main comparison and the ablations
| # | Experiment | Why |
|---|---|---|
| E3 | Matched-budget decomposition: engine only, engine search at the same budget (best-of-k, random edits), LLM on the same engine, LLM plus look→fix | the goal requires separating engineering, search and LLM gains |
| E4 | Scaling with circuit size (validity, fidelity, time against devices; ALIGN up to 978 devices) | AMSchem's Hard tier stops at 20 or more devices and fails 29–86% |
| E5 | Backbone sensitivity: at least 2 more LLMs on B1 and a val subset | AMSchem reports 3 backbones; needs an API budget (decision 1) |
| E6 | Human study (MOS, pairwise) | AMSchem has 15 raters; needs raters (decision 3) |
| E7 | Robustness: anonymised netlists (renamed nets, shuffled lines); run-to-run variance from 3 repeated runs on a subset | one draft has an SD of about 0.05 DF-X, so variance must be reported |
| E8 | Hierarchy: cells preserved and verified by netlisting, against flattened baselines | AMSchem's future work; already supported |
| E9 | Downstream utility: a VLM / schematic reader reads our image back to a netlist (machine readability against official drawings and baselines); optionally AMSchem's AnalogCoder loop | AMSchem has a downstream experiment |
| E10 | Failure analysis by category, with a qualitative gallery including failures | no average may hide a type |
| E11 | Editor portability: the same plan exported to Virtuoso (offline SKILL prototype) on a subset | stronger claim of editor-native generation |

Main paper, 6 pages: main table (B1 + B2 + B3), ablations with diagnostics, E3, E4, E6, a qualitative figure and
the failure taxonomy. Compact tables for E5, E7, E8 and E9. E11 is one paragraph.

## 3. Gap analysis (state on 2026-11-22)

**Already at or above the bar:**
- benchmark B2 (scale, hygiene, noise ceiling);
- certified gate and hierarchy;
- editor-native output;
- EEschematic, LLM-direct, ELK, rules and oracle in the harness;
- DF-X;
- engine readability, merged after the final gate:
  - area -38% to -57%;
  - oracle bends 40 against official 24 on complex probe pairs.

**Missing or below the bar:**
1. **Benchmark and metrics.** B1 is downloaded but not yet imported, and AMSchem's metrics and R_overlap are not implemented.
2. **Baselines.**
   - AMSchem itself is not re-implemented.
   - Weave is not run in round 7 (permission).
   - The few-shot LLM-direct variant is missing.
3. **Components** are not yet a clean set of 4 strong ones:
   - the brief and the prior hints are neutral;
   - look→fix gained only +0.006 historically;
   - the draft-to-B gain is +0.015.

   The LLM's own gain over LLM-direct on probe30 is +0.036; this has to grow and be significant on the 90 pairs.
4. **Backbones.** Only one (decision 1).
5. **Human study.** No raters yet (decision 3).
6. **Compute.** The subscription's weekly limit was reached on 2026-11-21. A full draft call takes 2–19 min and up
   to 59k output tokens. The plan below estimates 15k–18k model calls. Agent and workflow overhead must be kept
   small, and runs sized to the limit.

## 4. Revised goal (proposed; replaces the parts of the standing goal it contradicts)
In Chinese, for the user's goal statement:

> 目标修订（2026-11-22）：以 AMSchem（arXiv:2611.12333）为直接竞品，论文质量和规模不低于它，framework 达到 SOTA。
> 在三个 benchmark 上验证：AMSchem-Bench-40（对方的数据和指标）、我们的多来源官方原图 benchmark（test_llm 573）、
> ALIGN 真实设计（规模、层次、无参考指标）。至少 5 个外部基线在同一 gate 和评价下运行：AMSchem（按论文复现，同一
> backbone）、EEschematic、Weave、LLM-direct（含 few-shot）、ELK。方法收敛为 4 个强 component（挖掘的制图规范 +
> 检索；编辑器原生草图 + 意图提升 + 精确实现；编辑器内认证的 look→fix；无参考选择），每个都要在消融中显著有效，
> 并有机制诊断；无效的删除。指标覆盖认证有效性（含 AMSchem 的 Valid 与 R_overlap）、对官方原图的结构保真（DF-X
> 及 AMSchem 的 S_rel / S_orient / S_cross / S_bend）、无参考可读性、人评 MOS（≥10 名工程师，盲评）和成本。除主
> 对比和消融外，完成同预算分解、规模扩展、backbone 敏感性、鲁棒性与方差、层次化、下游可读性、失败分析和
> Virtuoso 可移植性实验。其余原目标（Xschem 编辑器、模型接入层、数据卫生、按数据集/类型/复杂度报告、PPT、代码与
> 结果交付、commit push）保持不变。

## 5. Plan, in order (each step committed and pushed)
1. **Engine.** Run the readability workflow's final xschem gate on dev_confirm90 (deterministic, no model calls),
   then merge `r7-readability` into the dev branch.
2. **Metrics.**
   - Implement AMSchem's metrics and R_overlap exactly as published, tested on hand cases.
   - Add them to analyze7 and re-score the existing dev records (offline).
3. **B1.** Obtained 2026-11-22 as AMSchem Core40, local only (THIRD_PARTY.md):
   - 40 cases: 13 Easy, 20 Medium, 7 Hard;
   - families: Bandgap 7, Comparator 8, DIDO 7, DISO 7, LDO 8, SISO 3;
   - per case: a Spectre netlist, a human-drawn reference image and a validated ground-truth geometry IR.

   AMSchem's reported per-tier table is quoted in results/r8/amschem_reported.md. Still to do: import the Spectre
   netlists, convert the ground-truth IR to our reference drawing IR, and verify each reference's connectivity
   against its netlist.
4. **Components.** Removals per section 2: the brief text out, plus the reference clean-up; C out. Re-measure the
   prior hints, B′, R4 and W_ARRANGEMENT offline on the merged engine. Redesign look→fix (K3) and its diagnostics.
   Record the decisions in EXPERIMENT_PROTOCOL before any live run.
5. **AMSchem re-implementation** (`baselines/amschem7.py`):
   - DrawingIntent: an 18-block VF3-style matcher, the plan and the refine step.
   - SchematicIR generation in our drawing IR, the validator, a bounded repair.
   - Risk regions and the visual critic.
   - Our gate on its output. A smoke run on dev pairs.

   Also the few-shot LLM-direct variant.
6. **Live dev runs** at one commit on dev_confirm90:
   - the method;
   - the 4 ablations;
   - matched controls;
   - LLM-direct with and without few-shot;
   - AMSchem;
   - EEschematic, on the probe;
   - Weave, if permitted.

   Then val60 go/no-go and the freeze.
7. **Test runs at the freeze:**
   - B2: test_llm 573 for the method and LLM-direct;
   - B2: test_ablation 150 for the ablations, AMSchem and few-shot;
   - B2: a pre-registered sub-subset for EEschematic;
   - B1: all 40 for every arm;
   - B3 in full.

   Then E4, E7, E8, E9 and E10.
8. **Human study package** (study page, key and protocol) for decision 3. **Backbone runs** if decision 1 allows.
9. **Deliverables.** Tables, PPT (`make_deck.py --root`), paper (`paper/r7/` becomes the round-8 paper), README, push.

## 6a. Decisions taken by the user (2026-11-22)
- **Live runs.** The probe head-to-head first, on the 30 dev probe pairs at one commit (runs/r8_probe_83eefe70):
  - the method;
  - draft-only (derived);
  - LLM-direct;
  - AMSchem and AMSchem Direct-IR;
  - every deterministic arm, including Weave.
- **Backbones.** No API of other vendors for now. The backbone study (E5) uses the Claude family on the subscription
  CLI: Opus 5.5 (the main backbone), Sonnet 5.5 and Haiku 5.5 (profiles claude-code-sonnet55 / claude-code-haiku55).
  - It starts with a 5-pair pilot (runs/r8_backbone_029c670a) of the method and AMSchem.
  - Cross-vendor generality (GPT, Gemini) is a stated limitation until keys exist.
- **Weave.** Approved. It is run through its official CLI and judged on its own verification (BASELINES.md "Weave").

## 6. Decisions only the user can make
1. **API budget for the backbone experiment (E5).** Two more LLMs on about 100 cases × 2 arms. The size of that
   budget is an estimate, not measured; it can be measured on a 5-case pilot before any spending. Without it: one
   backbone, stated as a limitation.
2. ~~Contact with the AMSchem authors~~: not needed. The benchmark was downloaded from their page.
3. **Human raters.** At least 10 analog engineers for about 1 hour each, for MOS and pairwise ratings.
4. **Permission to run Weave's official Node.js CLI** (third-party code, pinned commit 31532c9) in this container.
5. **The compute plan.** About 15k–18k model calls over roughly 2–3 weeks on the subscription. Alternatively:
   EEschematic on 30 test pairs only, and AMSchem on 150.
