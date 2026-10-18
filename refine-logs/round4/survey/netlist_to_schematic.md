# Topic A survey (round 4): automatic schematic generation, netlist-to-schematic, circuit-diagram generation

Compiled 2026-10-18 for ANCHOR (DAC 2027). It extends `idea-stage/lit/{C,D,E}*.md` (2026-10-02) and does not repeat them.
Here "new" means the item was missing from the earlier survey, or its status or details changed.
The earlier survey's tables on readability metrics, ELK options, draw.io tooling and graph matching still hold. They are only cross-referenced here.

**Legend**
- **[V]**: checked this session against the primary source (arXiv page or HTML, publisher or Crossref record, Semantic Scholar record, or repository).
- **[V-meta]**: bibliographic record checked (Crossref, Semantic Scholar or DBLP-equivalent); the body was not read.
- **UNVERIFIED**: could not be confirmed; do not cite as fact.

---

## 0. Key question: who compares a generated schematic to a human or reference drawing, and with what metric?

**Short answer.** In netlist-to-schematic generation, **only Schemato** compares quantitatively against the human-drawn schematic. Its metrics are:
- **pixel-level MSSIM** between LTspice screenshots of the generated and the original `.asc`;
- **BLEU** on the `.asc` text.

Its third metric, GED, compares connectivity only, not the drawing.

No paper in this area measures placement- or structure-level agreement with a designer's drawing: device positions, relative arrangement, functional grouping, orientation, or the choice of wire versus label. The closest methodological precedents are outside EDA:
- HOLA: a human-drawn arm in a blinded ranking study, plus a task study.
- DeepDrawing: Procrustes similarity to ground-truth layouts.
- Diagram-MMU: object-level bounding-box IoU F1 against a reference render.
- SciFlow-Bench: structure recovered by inverse parsing, compared with a ground-truth graph.

| Work | Reference used | Metric vs reference | Layout-level? | Notes |
|---|---|---|---|---|
| **Schemato** (MLCAD'25) [V] | Original human-drawn `.asc` (Circuits-LTSpice, 117) | **MSSIM** of cropped LTspice screenshots; **BLEU** of `.asc` text; GED of re-netlisted connectivity | Pixel-level only | MSSIM 0.22 (Schemato) vs 0.03–0.07 (GPT-4o). Averaged over compilable outputs only. |
| Weave (arXiv'26) [V] | Original `.asc` used only as the netlist source | None. Exact net-partition MATCH only | No | States that it "does not yet report the crossing, bend, or visual-similarity metrics". |
| EEschematic (ISCAS'26) [V] | None | Author-judged aesthetics, 3 circuits | No | |
| Hsu & Lin (MLCAD'22) [V] | Two unnamed commercial tools | Bends, crossings, building-block compliance | No | No human-drawn arm (patent US 12,475,291 tables). |
| AEM-PCB Reverser (TCAD'24) [V-meta] | "schematics designed by human engineers" (abstract) | Aesthetic Evaluation Metric (AEM) | Partly (AEM score) | How the human comparison is done is **UNVERIFIED** (paywalled letter). |
| Yang et al. (Discover AI'26) [V] | None (AEM only) | AEM, convergence | No | 18 PCB netlists. |
| SchGen (arXiv'26) [V] | Source KiCad design (SparkFun) | Netlist Jaccard/P/R; overlap count; expert check on 100 designs | No | The reference layout exists but is not compared. |
| pcbGPT (arXiv'26) [V] | Reference DSL design | Component/attribute/connectivity similarity (κ=0.941 vs humans) | No | |
| MultModLM (arXiv'26) [V] | **Deliberately none** ("schematics are not unique") | 8-item rubric; LLM-judge vs human κ = 0.013 / 0.000 | No | Strong warning against uncalibrated LLM judges. |
| AMSnet 2.0 (ICLAD'25) [V] | Human images → OpenAccess schematics | Netlist F1 only; layout reconstruction shown qualitatively | Qualitative | Provides **positional data** (see §8). |
| HOLA (TVCG'16) [V] | Best human layout per graph | Blinded 3-way ranking (Friedman + Nemenyi); task error and time | Yes (perceptual) | Mean rank: Human 1.75, HOLA 1.80, yFiles 2.46. |
| DeepDrawing (TVCG'20) [V-meta] | Ground-truth layouts | Procrustes statistic R² (0 = identical) | Yes (geometric) | Invariant to translation, rotation and scale. |
| Diagram-MMU (arXiv'26) [V] | Reference TikZ render (403 circuitikz diagrams) | Mean F1 over type/text/color/**bbox IoU≥0.3** | Yes (object boxes) | Diagram-to-code, not netlist-to-schematic. |
| SciFlow-Bench (arXiv'26) [V] | Canonical GT graph | Structure recovered by inverse parsing | No (structure) | Analogue of ANCHOR's saved-file verification. |

**Implications for ANCHOR (round-4 goal §4).**
- A reference-based, placement-level metric suite is an open niche, and the data to support it now exists (§8).
- MultModLM and HOLA both show that a single "correct" drawing does not exist: human layouts differ, and HOLA's algorithm ties the human layout.
- Reference metrics should therefore be **relational and tolerant**, should be validated against human judgments, and should be reported **alongside** convention metrics rather than replace them (§9).

---

## 1. Status corrections to the 2026-10-02 survey

| Item | Earlier survey | Now | Evidence |
|---|---|---|---|
| EEschematic | "preprint, venue UNVERIFIED" | **IEEE ISCAS 2026, pp. 822–826**, DOI 10.1109/ISCAS66217.2026.11562002 | Crossref [V] (also in sibling `llm_analog_design.md`) |
| SINA | arXiv 2607.01609 only | **Two versions**. (a) DATE 2026, pp. 1–3, DOI 10.23919/DATE69613.2026.11539285, = arXiv 2601.22114 (Aldowaish, Karumanchi, Chiang, Noorzad, Fayazi). (b) Extended "Fully Automated…" arXiv 2607.01609 (adds Habib, Murphy, Cao; IC + PCB, crossing detection) | Crossref, arXiv [V] |
| Image2Net | arXiv 2508.13157, venue unknown | **ISEDA 2025, pp. 807–816**, DOI 10.1109/ISEDA65950.2025.11100581. Code/data: github.com/LAD021/ci2n_datasets (Apache-2.0) | Crossref, GitHub [V] |
| AMSnet 2.0 | "LAD25" | **IEEE ICLAD 2025, pp. 242–248**, DOI 10.1109/ICLAD65226.2025.00014 | Crossref [V] |
| AMSNet | authors UNVERIFIED | LAD 2024, pp. 1–5, DOI 10.1109/LAD62341.2024.10691781. Authors Tao, Shi, Huo, Ye, Li, Huang, Wu, Bai, Yu, Lin, He | Crossref [V] |
| Schemato | MLCAD 2025 | DOI 10.1109/MLCAD65511.2025.11189059, pp. 1–7. 10 authors (Sony AI / SSS / EPFL / TUM) | Crossref + arXiv HTML [V] |
| Netlistify | MLCAD 2025 | DOI 10.1109/MLCAD65511.2025.11189145, pp. 1–8. No arXiv version. Best Artifact Award (NVIDIA page) | Crossref, NVIDIA page [V] |
| Masala-CHAI | venue UNVERIFIED | **Still arXiv-only.** No Crossref or DBLP record found. Code: github.com/jitendra-bhandari/Masala-CHAI (V2 multi-agent pipeline, May 2026) | Crossref search, local clone [V] |
| Weave | author only | Senol Gulgonul, **Ostim Technical University, Ankara**. 6 pp. v1 only (4 Jul 2026). Engine v1.3.0: ADI 89.6% in repo vs 88.4% in paper | arXiv HTML, `refs/weave/cli/BENCHMARK.md` [V] |
| Hsu & Lin | MLCAD 2022 | Also indexed as IEEE DOI 10.1109/MLCAD55463.2022.9900093. Patent tables give per-circuit numbers (§2.4) | Crossref, Google Patents [V] |
| Lee & McNamee "ICCAD'92" | listed | Confirmed: "Aesthetic routing for transistor schematics", ICCAD 1992, pp. 35–38, DOI 10.1109/ICCAD.1992.279400 | Crossref [V-meta] |

---

## 2. Direct netlist→schematic generators

### 2.1 Schemato (Matsuo et al., MLCAD 2025) [V]
- **Authors:** R. Matsuo, S. Uhlich, A. Venkitaraman, A. Bonetti, C.-Y. Hsieh, A. Momeni, L. Mauch, A. Capone, E. Ohbuchi, L. Servadei.
- **Problem and input/output:** netlist (`.net`) → LTspice `.asc` text. v1 also targeted CircuiTikZ, via `lt2circuitikz`.
- **Method:** Llama-3.1-8B-Instruct with LoRA (r=8, α=16), trained 10 epochs on 8 GPUs with torchtune/FSDP. The best prompt (P3) adds the sheet size; the best checkpoint is epoch 6.
- **Data:**
  - Pool: 27,092 `.asc` (22,045 GitHub + 5,047 LTspice XVII examples), filtered to 10,428 → 9,907 train / 521 validation.
  - Line-shuffle augmentation gives 44,995 training samples.
  - Test: 117 Circuits-LTSpice circuits.
  - Coordinates are recentered; simulation commands and comments are removed.
- **Metrics against the human reference:**
  - **GED** score = 1 − GED/(max N_nodes + max N_edges): NetworkX, 60 s timeout, generated vs reference netlist.
  - **MSSIM** on LTspice screenshots of generated vs **human-drawn** `.asc`, cropped.
  - **CSR**: compile success rate.
  - **BLEU** on `.asc` text.
  - GED and MSSIM are averaged only over compilable outputs; CSR-scaled values are also reported.
- **Results:** Schemato CSR 76.07%, GED 0.35/0.27 (raw/CSR-scaled), MSSIM 0.22/0.17, BLEU 22.17. GPT-4o (P5): CSR 63.25%, GED 0.23/0.15, MSSIM 0.03/0.02.
- **Limitations:**
  - Degrades above 5 components.
  - MSSIM is pixel-aligned, so it is sensitive to canvas offset and scale.
  - Single greedy run.
  - No code or model released.
- **Relevance:** the only prior work with a human-drawing comparison. MSSIM is a weak proxy for "drawn like a designer", which leaves an opening for a better reference metric.

### 2.2 EEschematic (Liu & Chitnis, ISCAS 2026) [V]
- **Code:** github.com/eelab-dev/EEschematic (MIT), local clone `refs/EEschematic`, last commit 2025-10-20. The repo contains notebooks and prompts only.
- **How the implementation works** (from `netlist_to_schema/*.txt`):
  1. `place_prompt` gives a one-shot JSON example. The LLM writes `componentInstances` with integer `origin{x,y}`, `rotation`, `flip` on a −60…60 grid.
  2. `optimise_prompt` lists 6 subcircuit templates (current mirror, differential pair, cascodes, …) with flip rules, e.g. "flip a FET horizontally adds 6 to x of G".
  3. `check_prompt` repairs missing VDD/GND/sources and overlaps closer than 5 units.
  4. A wiring algorithm, then `wire_correction*` prompts.
  5. Good and bad placement/wiring PNGs serve as visual exemplars for Visual-CoT.
- **Evaluation:** 3 circuits (inverter, 5T-OTA, telescopic) × 10 trials, with author-judged aesthetics. There is no human reference and no baseline.
- **Relevance:** the LLM directly emits coordinates. ANCHOR's CP-SAT design is the stronger alternative, and its "LLM adds little" result is consistent with EEschematic needing heavy rule prompts.

### 2.3 Weave (Gulgonul, arXiv 2607.03835, Jul 2026) [V]
- **Method:** deterministic.
  1. Parse the netlist and classify nets (ground / rail / signal).
  2. Lay out signal components with elkjs layered (Sugiyama). Feedback loops, divider legs, shunts and supply corners are handled as placement patterns.
  3. Snap to LTspice's 16-unit grid, using a 5,093-symbol pin table.
  4. Round-trip verifier (exact net partition).
  5. "Safe-mode ladder": switch patterns off until the verifier accepts.
- **Code:** single-file browser tool plus Node CLI (`refs/weave/cli/core.js`, ~1.2k lines). Functions include `classifyNets`, `railLabel`, `netDepths`, `detectOp`, `chooseRotation` and `convert`.
- **Results:**
  - Circuits-LTSpice: 117/117 compile and MATCH.
  - ADI demos: 3,460 netlistable → 3,060 MATCH (88.4%), 285 partial, 115 errors. The repo reports 89.6% with engine v1.3.0, and also checks the outputs with an independent LTspice re-netlist.
- **Limitations (stated):** aesthetics are not measured; dense multi-pin power modules fail; cascades become long chains; no analog conventions such as diff-pair symmetry or mirrors.
- **Related-work list (useful lineage):** FITEE review, Swinkels & Hafer, Jehng ASG, Arsintescu, Wu, Naveen & Raghunathan, SPAR, Hsu & Lin, Lee & McNamee ×2, AEM-PCB Reverser, GraphClusNet.

### 2.4 Hsu & Lin, MLCAD 2022 (and AnaGlobe patent US 12,475,291 B2) [V]
- **Method:**
  1. Building-block classification into vertical, horizontal and 2-D alignment types.
  2. Current-flow device leveling, with rules for differential pairs and current split/merge.
  3. A PPO agent moves symbols on a checkerboard. Reward = −(w·block area + w·net crossings + w·wire bends + w·wirelength).
  4. Pattern routing (L/I/tree) plus line-search maze routing, then post-route spacing.
  5. EDIF output.
- **Benchmark:** 5 circuits:
  - LPF with op-amp, 11 devices;
  - 3-stage TIA, 18;
  - folded-cascode op-amp, 22;
  - fully-differential op-amp, 24;
  - VGA, 38.
- **Results (patent Table II):**
  - Bends: lower than "Commercial Tool I" on all 5 circuits (e.g., FC op-amp 13 vs 15; VGA 23 vs 40).
  - Compliant blocks: 83–100% vs 56–100%.
  - Crossings: worse than Tool I on the VGA (43 vs 34).
  - Ablation without block features drops compliance to 39–78%.
- **Comparison:** no human-drawn arm. Runtime under 1 min per circuit. No code.

### 2.5 AEM-PCB Reverser (Yang et al., IEEE TCAD 43(5):1608–1612, 2024) [V-meta]
- **Authors:** Jie Yang, Kai Qiao, Shuhao Shi, Baojie Song, Jian Chen, Bin Yan (Information Engineering University, Zhengzhou).
- **Contribution:** an "aesthetic evaluation metric" (AEM) for PCB schematic quality, plus RL placement that maximizes AEM.
- **Claim:** the abstract says it generates schematics "comparable to those designed by human engineers". How that comparison is done is **UNVERIFIED** (paywalled letter).
- **AEM form** (from the follow-up's Eq. 1–2 [V]): per-route score R_L = R_b/α + (α−1)(R_b − P)/α, where
  - R_b = alignment-dependent baseline;
  - P = length penalty;
  - α = 2;
  - discount factors D_WB (bends) and D_NC (net crossings) multiply the score, averaged over m routes.

### 2.6 Yang et al., "An efficient and high-quality circuit schematic generation method based on action mask and graph neural network", Discover Artificial Intelligence 6 (2026) [V]
- Open access, CC BY-NC-ND. Full text read via Springer.
- **Method:**
  - A GNN predicts the component placement order, replacing the fixed order of AEM-PCB.
  - An invalid-action mask on an 8×12 grid.
  - Pattern routing.
  - A2C-style RL in the "Sch-painter" environment.
- **Data:** 18 real PCB netlists.
- **Metrics:** mean AEM over the last 5 episodes, max AEM, convergence gain.
- **Results:** about +11% AEM and about 27% faster convergence.
- **Limitations:** no human-reference comparison; tiny grid; PCB-oriented.

### 2.7 Review: Yang et al., "A review of automatic schematic generation techniques and their application to printed circuit boards", FITEE 26(9):1534–1550, 2025 [V-meta]
- **Content:** a taxonomy of layout methods (heuristic vs DRL), routing methods (maze, A*, pattern, Steiner) and PCB reverse-engineering challenges.
- **Reference list** (seen on the journal page): it is the best single bibliography of the classical lineage (§5).
- **Gaps:** its evaluation-metric content is not visible (paywalled). The full text was not read.

### 2.8 Tools and non-paper generators
- **asg** (Aidan Goettsch, WOSET 2020 slides; github.com/aidangoettsch/asg, MIT, `pip install asg`) [V]:
  - SPICE netlist (typically qflow gate-level) → **Xschem or KiCad EESchema**.
  - Constraint-scoring optimizer: score each constraint, maximize them one at a time.
  - Analog schematics are listed as "future work".
  - An open-source baseline that emits Xschem, ANCHOR's native target.
- **Lcapy** (M. Hayes, PeerJ CS 8:e875, 2022) [V]: netlist **with orientation hints** (`right`, `down`, `size=`) → CircuiTikZ.
  - x and y node coordinates are solved independently by a graph algorithm; components may stretch, never shrink.
  - Requires hints, so there is no auto-layout.
  - Relevance: a precedent for a relational layout DSL compiled by a constraint solver, which is ANCHOR's plan→CP-SAT idea.
- **d3-hwschematic** (Nic30; EPL-2.0) [V]: hardware schematic viewer using elkjs with port-constrained layered layout. An ELK-based digital precedent next to netlistsvg.
- **virtuoso-bridge-lite** (Arcadia-1 and forks; GitHub) [V]: an LLM-agent ↔ Cadence Virtuoso bridge. Its schematic import path uses Virtuoso's own `spiceIn` for netlist→schematic. This is the commercial default ANCHOR's Virtuoso backend should be compared against once a PDK is available.
- Commercial generators: Cadence `spiceIn`, SpiceVision PRO, Cadence and Mentor patents. Already in survey C/D.

---

## 3. Specification/text → schematic (2026 wave; mostly PCB-level)

| Work | Venue | Output / how the drawing is made | Data | Metrics | Key result | Human/reference comparison | Code |
|---|---|---|---|---|---|---|---|
| **SchGen** (Q. Luo, R. Ma, X. Zhang, L. Qiu; UCSD/MSRA) | arXiv 2605.30345 (May 2026) [V] | Python API → KiCad `.kicad_sch`. **Relative offsets to anchor parts**, wiring by semantic pin name, "basic automatic routing" (`write_out_all_wires`). No solver. | 2,105 KiCad schematics (1,390 SparkFun designs), 500 test, 988 OOD GitHub | Validity (exec + ERC), spatial violations (bbox overlaps), netlist Jaccard/P/R vs source, expert check (100 designs, 2 experts) | Valid 82.0% vs 32.45% for raw KiCad text. Jaccard 49.08. Expert functional 60.5% vs 3.0%. GPT-5.2 valid 67.89%. | Netlist only. The source layouts are not compared. | github.com/microsoft/SchGen (MIT); HF `microsoft/SchGen_dataset` [V] |
| **PCBSchemaGen** (Zou et al., UT Austin) | arXiv 2602.00510 v2 (Jun 2026) [V] | SKiDL code → KiCad export. **No placement or routing.** | PCBBench 62 + OSE 165 tasks | Pass@1/5 (n=15) via a 5-layer verifier (reward in [0,1]) | Gemma-4-31B 81.3% vs Circuitron 41.9%. Verifier κ=0.91 vs engineer. | No | github.com/HZou9/PCBSchemaGen_v2 |
| **pcbGPT** (King, Kehrberg, Beigl, Röddiger; KIT/Bosch) | arXiv 2606.01188 [V] | Python circuit DSL → editable KiCad draft. Layout out of scope. | 20 tasks | Comparator vs reference DSL (0.4 comp + 0.2 attr + 0.4 conn); pass@k = exact match | gpt-5.3-codex pass@1 0.90. Comparator κ=0.941 vs humans. | Connectivity only | none found |
| **CircuitLM** (Al Hasan, Raiyan, Alvee, Sadik; IUT Dhaka) | arXiv 2601.04505 [V] | 5 agents → CircuitJSON. **Force-directed placement + Manhattan routing** (SVG). | 100 prompts, 50-part KB | DMCV = 0.6·logic + 0.4·compliance, judged by Claude Sonnet 4.5 | Gemini 2.5 Flash 8.50/10 | 3 engineers audited 25%. "Correlate strongly", **no coefficient reported**. | "upon acceptance" |
| **MultModLM** (Kulkarni, Pudukotai Dinkarrao [sic, arXiv listing]) | arXiv 2606.27666 [V] | RTL → PNG image generated directly by the LLM | 99 RTL modules | 8 Boolean rubric items (incl. C8 visual clarity); cross-model + human | Accuracy ≈0.30. **LLM-vs-human κ 0.013 (GPT), 0.000 (Gemini).** | No reference by design | none |
| HWE-Bench (Qiu, Xiao, Pan) | arXiv 2603.18102 [V] | Board-level schematic from requirements and datasheets | 300 tasks | Static ERC + simulation | Best model 8.15% pass | No | — |
| PCBCover (Zhao et al.; BIT) | Chinese J. Computers 48(12):2893–2911, 2025 [V-meta] | A2C RL generating test schematics to find bugs in KiCad/Ngspice | — | Static and dynamic coverage | 13 confirmed bugs | n/a (tool testing) | — |
| Gao & Qiu, schematic **symbol** generation | MLCAD 2024, DOI 10.1145/3670474.3685944 [V-meta] | ML-aided generation of schematic symbols in PCB EDA | — | — | — | — | — |

**Takeaways.**
1. The PCB community converges on **code/DSL + deterministic verifier + pass@k**, the same pattern as ANCHOR's saved-file verification. Nearly all of these works sidestep layout quality.
2. Where layout is produced, it comes from LLM relative offsets (SchGen) or force-directed placement (CircuitLM). There is no constraint solver and no convention model.
3. MultModLM quantifies how unreliable LLM-as-judge is for schematic quality (κ≈0). ANCHOR's readability evaluation must not rest on an uncalibrated VLM judge.

---

## 4. Inverse direction (image → netlist): readers and **sources of human drawings with positions**

| Work | Venue | Method | Data | Result | Positional data useful as a layout reference? | Code |
|---|---|---|---|---|---|---|
| **AMSnet 2.0** (Shi, Tao, Gao, Huang, Wang, Yu, Lin, He) | ICLAD 2025 [V] | U-Net wire segmentation + rule post-processing; YOLO11 elements; reconstruction to OpenAccess (Virtuoso) "reproducing the element layout, net positions" | **2,686 circuits** (Razavi textbook + 2024 China Postgraduate IC Innovation Competition), 1,986/500/200 split | Netlist F1 90.19 / 84.17 / 80.39 (easy/med/hard) | **Yes.** YOLO bbox + rotation per element, wire segments (start/end), crossing labels, Spectre netlists, OA schematics. Release "upon acceptance": **availability UNVERIFIED** | labeling platform only |
| AMSNet | LAD 2024 [V] | heuristic image→netlist | 792–894 circuits (counts inconsistent across papers) | — | Partial | initial netlists only |
| **Image2Net** (Xu et al., 13 authors) | ISEDA 2025 [V] | hybrid detector + orientation/mirror classifier + jumper (crossing) detector | 2,914 diagrams, 84,195 annotations; **104 human-verified diagram–netlist pairs** | Success 80.77%; NED 0.116. NED = GED / (#comp + #nets + #ports) | **Yes, partial.** Labelme component boxes + orientation/mirror classes; no wire geometry | github.com/LAD021/ci2n_datasets (Apache-2.0) [V] |
| **Netlistify** (Huang, Chen, Ho, Kang, M. P.-H. Lin, W.-H. Liu, H. Ren) | MLCAD 2025, Best Artifact [V] | YOLOv8 + ResNet orientation + DETR wire/net extraction | 100k schematic images (HF `hanky2397/schematic_images`); generator not documented | — | YOLO bbox + R0/R90/R180/R270, HSPICE netlists. Likely synthetic, so **not a human reference**. | github.com/NYCU-AI-EDA/Netlistify [V] |
| **SINA** | DATE 2026 (3 pp.) + arXiv 2607.01609 [V] | YOLOv11/YOLOv8-pose + connected-component labeling + EasyOCR + GPT-4o; graph-isomorphism check | >700 annotated training schematics; 40 IC test | 96.67% overall vs Masala-CHAI 35.5% | Intermediate bboxes and pin coordinates (not exported) | anonymous.4open.science/r/SINA-213F |
| PCBnet (Huang et al., 18 authors incl. T.-J. Lin, L. He) | arXiv 2608.27923, ICLAD 2026 accepted [V] | vision + topology + multi-agent correction | 300+ real PCB schematics, 50k components | Connectivity 84.47% | Pin/wire annotations (PCB) | none listed |
| AnalogMaster (Qin et al.) | arXiv 2604.20916 [V] | ICL + intent reasoning image→netlist, then sizing and layout | 15 circuits | GPT-5 Pass@1 92.9% | No | none |
| Masala-CHAI | arXiv 2411.14299 v5 [V] | YOLOv8 + Deep-Hough + GPT-4o; V2 adds 3 agents + ngspice judge | 7,500 claimed; **1,815 images in the repo** (local clone) | AnalogCoder Pass@1 +46% | YOLO component boxes (intermediate) | github.com/jitendra-bhandari/Masala-CHAI [V] |
| Modular graph extraction (Bayer, van Waveren, Dengel) | arXiv 2402.11093 (submitted to ICDAR'24) [V] | detection + segmentation + orientation regression on hand-drawn images | CGHD (Zenodo; ~3.3k images, v15) | — | bbox + rotation, hand-drawn | DFKI/cghd |
| Hemker et al., "From Schematics to Netlists…" | Adv. Radio Sci. 22:61–75, 2024 [V-meta] | DL image→netlist | — | — | — | — |
| "A Fully Automated SPICE-Compatible Netlist Extraction From Image…" | IEEE Access 2026, DOI 10.1109/ACCESS.2026.3656316 [V-meta] | DL + preprocessing | — | — | — | — |

---

## 5. Classical schematic generation lineage (all [V-meta] via Crossref unless noted)

| Year | Work | Venue | Idea (from title/abstract/secondary sources) |
|---|---|---|---|
| 1985 | A. Arya, V. V. Swaminathan, A. Misra, A. Kumar, "Automatic Generation of Digital System Schematic Diagrams" | DAC'85, 388–395, DOI 10.1109/DAC.1985.1585970 | early digital generator |
| 1989 | L. Stok, G. P. Koster, "From network to artwork" | DAC'89, 686–689, DOI 10.1145/74382.74504 | netlist → logic drawing |
| 1989 | T. D. Lee, L. P. McNamee, "Structure optimization in logic schematic generation" | ICCAD'89, 330–333, DOI 10.1109/ICCAD.1989.76964 | annealing-style structure optimization |
| 1990 | G. M. Swinkels, L. Hafer, "Schematic generation with an expert system" | IEEE TCAD 9(12):1289–1306, DOI 10.1109/43.62774 | knowledge-based horizontal/vertical ordering |
| 1991 | Y.-S. Jehng, L.-G. Chen, T.-M. Parng, "ASG: Automatic schematic generator" | Integration 11(1):11–27, DOI 10.1016/0167-9260(91)90004-5 | heuristic placement/routing "close to human design" (per Yang'26) |
| 1992 | B. Naveen, A. Savargaonkar, K. S. Raghunathan, "N2S: An Automatic Netlist to Schematic generator" | VLSI Design'92, 263–267, DOI 10.1109/ICVD.1992.658059 | → D&T'93 journal version |
| 1992 | T. D. Lee, L. P. McNamee, "Aesthetic routing for transistor schematics" | ICCAD'92, 35–38, DOI 10.1109/ICCAD.1992.279400 | transistor-level aesthetic routing (initials inferred from 1989) |
| 1993 | B. Naveen, K. S. Raghunathan, "An automatic netlist-to-schematic generator" | IEEE D&T 10(1):36–41, DOI 10.1109/54.199803 | channel routing |
| 1993 | S. T. Frezza, S. P. Levitan, "SPAR: a schematic place and route system" | IEEE TCAD 12(7):956–973, DOI 10.1109/43.238032 | integrated place-and-route for schematics |
| 1993 | J. A. Rowson, US 5,187,784 | patent (earlier survey) | ordering constraints for readability |
| 1996 | B. G. Arsintescu, "A method for analog circuits visualization" | ICCD'96, 454–459, DOI 10.1109/ICCD.1996.563593 | symmetric pairs on a grid; analog |
| 2000 | N.-H. Kim, K.-S. Kim, K.-M. Choi, J.-T. Kong, "RightTopologizer: an efficient schematic generator for multi-level optimization" | IEEE ASIC/SOC'00, 387–391, DOI 10.1109/ASIC.2000.880769 | |
| 2009 | Y. Wu, "Novel method of analog circuit schematic synthesis" | ASICON'09, 1209–1212, DOI 10.1109/ASICON.2009.5351191 | function blocks along signal flow; book chapter "Analog-Aware Schematic Synthesis" (InTech 2011, DOI 10.5772/14547) |
| 1998 | C. R. Lageweg, "Designing an Automatic Schematic Generator for a Netlist Description" | TU Delft tech. report (cited in FITEE review) | UNVERIFIED (not checked directly) |
| 1991 | "Development of an automatic schematic generator" (J. KITE-A, Korean) | earlier survey [V-meta] | 5-stage decomposition |

Observation:
- None of the classical papers reports a quantitative comparison with designer drawings. Most were evaluated by example figures (UNVERIFIED for papers whose bodies were not read).
- "Close to human design" claims (ASG, AEM-PCB) are qualitative.

---

## 6. Graph-drawing tools, data-flow layout, and human-reference layout studies

### 6.1 ELK lineage (port-constrained layered layout; the engine under Weave, netlistsvg, d3-hwschematic) [V-meta]
- M. Spönemann, H. Fuhrmann, R. von Hanxleden, P. Mutzel, "Port Constraints in Hierarchical Layout of Data Flow Diagrams", GD 2009, LNCS 5849:135–146 (2010), DOI 10.1007/978-3-642-11805-0_14.
- L. K. Klauske, C. D. Schulze, M. Spönemann, R. von Hanxleden, "Improved Layout for Data Flow Diagrams with Port Constraints", Diagrams 2012, LNCS 7352:65–79, DOI 10.1007/978-3-642-31223-6_11.
  - Validated on Ptolemy models.
  - Motivation cites the estimate that about 30% of Simulink users' time goes to manual layout (Klauske & Dziobek). That source was not checked directly.
- C. D. Schulze, M. Spönemann, R. von Hanxleden, "Drawing layered graphs with port constraints", JVLC 25(2):89–106, 2014, DOI 10.1016/j.jvlc.2013.11.005.
- U. Rüegg, S. Kieffer, T. Dwyer, K. Marriott, M. Wybrow, "Stress-Minimizing Orthogonal Layout of Data Flow Diagrams with Ports", GD 2014, LNCS 8871:319–330, DOI 10.1007/978-3-662-45803-7_27 (arXiv 1408.4626). The LNCS volume number is UNVERIFIED.
- Graphviz: J. Ellson et al., "Graphviz—Open Source Graph Drawing Tools", GD 2001, LNCS 2265:483–484 (2002), DOI 10.1007/3-540-45848-4_57.
- netlistsvg (no MOSFET skin), Graphviz ortho port limitation, ELK option list: see survey D §2.1.

### 6.2 Studies that use human-drawn layouts as the reference
- **HOLA** (S. Kieffer, T. Dwyer, K. Marriott, M. Wybrow, TVCG 22(1):349–358, 2016, InfoVis'15 best paper) [V, full text read].
  - **Study 1:** 17 participants hand-laid 8 small orthogonal graphs. 66 others ranked the layouts in a tournament.
    - Best human layout µ̄ = 0.621 vs yFiles 0.415 (Wilcoxon p = 1.3e-9).
    - Humans keep some crossings and bends when doing so reveals symmetry, clusters, compactness or a grid.
  - **Study 2:** 3-way blinded ranking of Human vs HOLA vs yFiles (n≈80).
    - Mean rank 1.75 / 1.80 / 2.46 (Friedman p = 2.6e-15).
    - Nemenyi tests: HOLA and Human both beat yFiles; HOLA vs Human not significant.
  - **Task study on larger graphs:**
    - Shortest-path error 0.162 (HOLA) vs 0.548 (yFiles); time 12.3 s vs 29.2 s.
    - Neighbor-finding error 0.159 vs 0.349.
  - **This is the template for ANCHOR's human evaluation:** a human-drawn arm, blinded ranking, non-parametric tests and comprehension tasks. Code: Adaptagrams `doHOLA`.
- T. Dwyer et al., "A Comparison of User-Generated and Automatic Graph Layouts", TVCG 15(6):961–968, 2009, DOI 10.1109/TVCG.2009.109.
- H. C. Purchase, C. Pilcher, B. Plimmer, "Graph Drawing Aesthetics—Created by Users, Not Algorithms", TVCG 18(1):81–92, 2012, DOI 10.1109/TVCG.2010.269.
- F. van Ham, B. Rogowitz, "Perceptual Organization in User-Generated Graph Layouts", TVCG 14(6):1333–1339, 2008, DOI 10.1109/TVCG.2008.155.

### 6.3 Learned layouts measured against ground-truth drawings
- **DeepDrawing** (Y. Wang, Z. Jin, Q. Wang, W. Cui, T. Ma, H. Qu; TVCG, VIS 2019) [V-meta].
  - A graph-LSTM learns to mimic example layouts.
  - Loss and metric: **Procrustes statistic** R² ∈ [0,1], 0 = identical after translation, rotation and scale alignment.
  - Known critique (arXiv 2108.03632): a model that mimics a reference also inherits the reference's defects.
- O.-H. Kwon, K.-L. Ma, "A Deep Generative Model for Graph Layout", TVCG 26(1):665–675, 2020, DOI 10.1109/TVCG.2019.2934396.
- **No schematic-specific learned-layout work** that trains on designer coordinates (KiCad/LTspice/Virtuoso) was found.
  - The closest is GNN circuit completion: Said et al., Neural Comput. & Appl. 35(16):12145–12157, 2023, which uses LTspice and KiCad netlists for link prediction, not positions.
  - Another is the GNN that adds optimizing components to PCB schematics (arXiv 2506.10577).
  - The 2026 action-mask GNN (§2.6) predicts placement *order*, not designer positions.

---

## 7. Reference-based diagram metrics from adjacent fields

| Work | Venue | What is compared with the reference | Usable for ANCHOR? |
|---|---|---|---|
| **Diagram-MMU** (Bo et al., 10 authors) | arXiv 2608.12262 [V] | Generated vs reference TikZ are both compiled → SVG → semantic object model. F1_avg = ¼(F1_type + F1_text + F1_color + F1_bbox), with **bbox IoU ≥ 0.3**. Circuit subset: **403 circuitikz diagrams** (387 from the TikZ/PGF docs). | Object/bbox F1 needs a common frame (normalize by the matched-device bounding box). A CircuiTikZ backend could join this benchmark. |
| DiagramEval (C. Liang, J. You) | EMNLP 2025 (arXiv 2510.25761) [V] | Diagram-as-graph: "node alignment" and "path alignment" | Structure-level only |
| SciFlow-Bench (T. Zhang et al.) | arXiv 2602.09809 v3 [V] | Inverse parsing: the generated image is parsed to a graph and compared with the canonical GT graph | Same idea as ANCHOR's saved-file re-extraction. Cite as "structural recoverability". |
| Draw with Thought (Z. Cui et al.) | ACM MM 2025 (arXiv 2504.09479) [V] | Image → mxGraph XML (Plot2XML, 247 diagrams); human ratings of fidelity and aesthetics | Precedent for draw.io/mxGraph output plus a human similarity rating |
| DeTikZify (Belouadi, Ponzetto, Eger) | NeurIPS 2024, 37:85074–85108 [V-meta] | Image and code similarity to the reference; MCTS uses SelfSim (embedding cosine) as reward | Metric names beyond SelfSim are UNVERIFIED in this session |
| VCG-Bench, AutomaTikZ, VisJudge-Bench, "VLMs are blind" | earlier survey D §3 | — | Caveats for VLM judges |

---

## 8. Human-drawn ground truth available for netlist→schematic evaluation (answers round-4 goal §4)

| Source | Domain | What it gives | Exact coordinates? | Notes |
|---|---|---|---|---|
| **Circuits-LTSpice** (github.com/mick001/Circuits-LTSpice) | generic RLC/BJT/MOS/op-amp | 131 human-drawn `.asc`, 117 netlistable (shared test set of Schemato and Weave) | **Yes** (`.asc` WIRE/SYMBOL/FLAG) | Mean 11 parts, median 9. Few transistor-level analog IC circuits. |
| **ADI LTspice demo circuits** | board-level, IC-centric | 3,460 netlistable vendor-drawn `.asc` | **Yes** | Weave's corpus. Dominated by IC symbols, not transistor analog. |
| **AMSnet 2.0** | **transistor-level analog** (Razavi + competition) | bbox + rotation + wire segments + OA schematics + Spectre netlists | Near-exact (image space) | **Best fit for ANCHOR**, if released. Availability UNVERIFIED (ask the authors: Lei He group, UCLA/EIT Ningbo). Textbook figures risk LLM contamination. |
| **Image2Net validation** | analog IC diagrams | 104 human-verified diagram–netlist pairs; component boxes + orientation classes | Boxes only | Apache-2.0. Immediately usable for device-position agreement. |
| Masala-CHAI repo | textbook analog | 1,815 images + GPT-derived netlists | No (needs detection) | Netlists are not independently verified (SINA reports 35.5% accuracy on its 40-circuit test). |
| **ALIGN-public/examples** (local `refs/ALIGN-public/examples`) | analog IC | **6 human drawings**: `telescopic_ota/schematic.PNG`, `telescopic_ota_guard_ring/schematic.PNG`, `high_speed_comparator/high_speed_comparator.png`, `high_speed_comparator_charge_flow/high_speed_comparator.png`, `switched_capacitor_filter/switched_capacitor_filter.PNG`, `double_tail_sense_amplifier/double_tail_sense_amplifier.pdf` | No (images; device names match netlist names, e.g. M1–M10, mp0–mp7) | Checked this session. These give ANCHOR's own benchmark a small human-drawn reference subset that can be annotated by hand in about 1 h. The telescopic OTA drawing even marks blocks ("Differential pair", "Current Mirror"), which serves as functional-grouping ground truth. |
| SchGen dataset (HF `microsoft/SchGen_dataset`) | PCB (SparkFun) | 2,105 human KiCad schematics | **Yes** | Board-level, not analog IC. |
| Open-source Xschem/sky130 analog designs | analog IC | Human `.sch` with exact coordinates | **Yes** | **Not literature: a suggestion.** It would need its own collection and licence check. It is the most natural held-out, contamination-light, transistor-level source for ANCHOR's Xschem backend. |
| CGHD | hand-drawn, educational | bbox + rotation | image space | Simple circuits. |

---

## 9. Implications for ANCHOR

1. **Positioning (related-work matrix).**
   - Columns: netlist input; editable native output; verified connectivity *and parameters* (saved-file); analog conventions; LLM role; **reference-based layout evaluation**; human study; scale.
   - Schemato: compile/GED/MSSIM. Weave: exact connectivity. EEschematic: LLM coordinates. Hsu & Lin: RL + aesthetics. AEM line: PCB RL. SchGen/pcbGPT/PCBSchemaGen: PCB code generation.
   - Nobody combines exact verification with a convention model and a human-reference evaluation.
2. **Reference-based metric suite** (proposed, ours; cite the precedent for each). Use only device matches by name; ALIGN and AMSnet names match the netlist.
   - (a) **Pairwise relational agreement (PRA):**
     - Over device pairs, the fraction whose sign(Δx), sign(Δy) match the human drawing, with a tolerance band of about 0.5 symbol height.
     - Optionally weight by shared nets or blocks.
     - Report the max over {identity, horizontal mirror}, since a left/right-mirrored drawing is equally conventional.
     - Precedent: the relation accuracy used in LLM layout work (LayoutGPT/Holodeck style, survey D §3.3) and HOLA's finding that humans value structure over raw crossings.
   - (b) **Procrustes residual** on device centers, with **translation + uniform scale only** (no rotation: up/down carries meaning in schematics). Precedent: DeepDrawing.
   - (c) **Grouping agreement:** ARI/NMI between spatial clusters (or ANCHOR's functional blocks) and human block annotations; the ALIGN telescopic OTA has explicit dashed blocks.
   - (d) **Orientation agreement** (rotation/mirror per device, modulo symmetric equivalence; Image2Net-style orientation labels).
   - (e) **Net-representation agreement:** F1 of "net drawn as a label/rail vs a wire" against the human drawing. This directly tests the ANCHOR LLM's role ("which nets become labels") and could expose an LLM contribution that reference-free metrics (crossings/bends) cannot see.
   - (f) **Object bbox F1** (Diagram-MMU style) after normalizing to the drawing's bounding box.
   - (g) **MSSIM**, only for comparability with Schemato; flag it as offset-sensitive.
   - Keep all of these **secondary** to exact verification. Report them **alongside** convention metrics, because schematics are non-unique (MultModLM; HOLA's human layouts vary).
3. **Validate the metrics.**
   - Correlate (a)–(f) with blinded designer rankings on a subset, as HOLA did.
   - Do not use an LLM/VLM judge unless its agreement with humans is reported; MultModLM measured κ≈0.
4. **Human study design** (HOLA template):
   - 3 arms (designer drawing / ANCHOR / strongest no-LLM baseline such as Weave or ANCHOR-search-only), blinded ranking.
   - Friedman + Nemenyi tests.
   - Plus comprehension tasks (trace a net, identify the diff pair or mirror, find the output) with error and time.
5. **On "LLM adds little over strong search".**
   - Reference-free aesthetics (crossings/bends/area) are exactly what a CP-SAT search already optimizes, so equality there is expected.
   - The LLM's possible value lies in *designer-intent* dimensions: functional grouping, which nets become labels, and signal-flow placement of blocks. These are measurable only with human references, (c) and (e) above.
   - **Contamination:** textbook drawings (Razavi, as in AMSnet and Masala-CHAI) are likely in LLM pretraining data. Prefer ALIGN and competition circuits or held-out Xschem designs for the reference test.
6. **Baselines to add or mention:**
   - asg (Xschem output, MIT);
   - Lcapy (hint-driven CircuiTikZ);
   - Virtuoso `spiceIn` via virtuoso-bridge (once a PDK is available);
   - Weave (already used);
   - EEschematic (now ISCAS'26, so it is a peer-reviewed competitor).

---

## 10. UNVERIFIED / to-check
- AEM-PCB Reverser: how the "comparable to human engineers" evaluation is done (paywalled TCAD letter).
- AMSnet 2.0: whether the dataset and positional data are publicly released.
- Masala-CHAI: final venue (none found).
- PCBgen "DAC 2026" (mentioned in arXiv 2606.19795 per search snippet): not found; not cited.
- DeTikZify / AutomaTikZ exact metric names (DreamSim, KID, cBLEU, TED): not re-checked this session.
- DeepDrawing final pages (TVCG 26(1), 2020; Crossref shows only the 2019 early-access record).
- Lageweg 1998 TU Delft report; Klauske & Dziobek "30% layout time" estimate (secondary citation).
- Netlistify synthetic-image generator details (paper PDF behind Git LFS; not read).
- FITEE review body (paywalled; only the reference list was read).

---

## 11. BibTeX (verified entries; metadata from Crossref, arXiv, or publisher pages this session)

```bibtex
@inproceedings{matsuo2025schemato,
  author    = {Matsuo, Ryoga and Uhlich, Stefan and Venkitaraman, Arun and Bonetti, Andrea and Hsieh, Chia-Yu and Momeni, Ali and Mauch, Lukas and Capone, Augusto and Ohbuchi, Eisaku and Servadei, Lorenzo},
  title     = {Schemato -- An {LLM} for Netlist-to-Schematic Conversion},
  booktitle = {Proc. ACM/IEEE 7th Symposium on Machine Learning for CAD (MLCAD)},
  year      = {2025},
  pages     = {1--7},
  doi       = {10.1109/MLCAD65511.2025.11189059}
}
@inproceedings{liu2026eeschematic,
  author    = {Liu, Chang and Chitnis, Danial},
  title     = {{EEschematic}: Multimodal-{LLM} Based {AI} Agent for Schematic Generation of Analog Circuit},
  booktitle = {Proc. IEEE International Symposium on Circuits and Systems (ISCAS)},
  year      = {2026},
  pages     = {822--826},
  doi       = {10.1109/ISCAS66217.2026.11562002}
}
@misc{gulgonul2026weave,
  author        = {Gulgonul, Senol},
  title         = {Weave: Verified Netlist-to-Schematic Conversion via Layered Graph Layout},
  year          = {2026},
  eprint        = {2607.03835},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AR}
}
@inproceedings{hsu2022analogschematic,
  author    = {Hsu, Hung-Yun and Lin, Mark Po-Hung},
  title     = {Automatic Analog Schematic Diagram Generation based on Building Block Classification and Reinforcement Learning},
  booktitle = {Proc. ACM/IEEE Workshop on Machine Learning for CAD (MLCAD)},
  year      = {2022},
  pages     = {43--48},
  doi       = {10.1145/3551901.3556486}
}
@article{yang2024aempcb,
  author  = {Yang, Jie and Qiao, Kai and Shi, Shuhao and Song, Baojie and Chen, Jian and Yan, Bin},
  title   = {{AEM-PCB} Reverser: Circuit Schematic Generation in {PCB} Reverse Engineering Using Reinforcement Learning Based on Aesthetic Evaluation Metric},
  journal = {IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  volume  = {43},
  number  = {5},
  pages   = {1608--1612},
  year    = {2024},
  doi     = {10.1109/TCAD.2023.3340869}
}
@article{yang2026actionmask,
  author  = {Yang, Jie and Qiao, Kai and Chen, Jian and Shi, Shuhao and Chen, Chen and Yan, Bin},
  title   = {An efficient and high-quality circuit schematic generation method based on action mask and graph neural network},
  journal = {Discover Artificial Intelligence},
  volume  = {6},
  year    = {2026},
  doi     = {10.1007/s44163-025-00726-7}
}
@article{yang2025asgreview,
  author  = {Yang, Jie and Qiao, Kai and Chen, Jian and Chen, Chen and Guo, Lixiang and Yan, Bin},
  title   = {A review of automatic schematic generation techniques and their application to printed circuit boards},
  journal = {Frontiers of Information Technology \& Electronic Engineering},
  volume  = {26},
  number  = {9},
  pages   = {1534--1550},
  year    = {2025},
  doi     = {10.1631/FITEE.2400612}
}
@inproceedings{arya1985schematic,
  author    = {Arya, Anjali and Swaminathan, V. V. and Misra, Amit and Kumar, Anshul},
  title     = {Automatic Generation of Digital System Schematic Diagrams},
  booktitle = {Proc. 22nd ACM/IEEE Design Automation Conference (DAC)},
  year      = {1985},
  pages     = {388--395},
  doi       = {10.1109/DAC.1985.1585970}
}
@inproceedings{stok1989network,
  author    = {Stok, L. and Koster, G. P.},
  title     = {From network to artwork},
  booktitle = {Proc. 26th ACM/IEEE Design Automation Conference (DAC)},
  year      = {1989},
  pages     = {686--689},
  doi       = {10.1145/74382.74504}
}
@inproceedings{lee1989structure,
  author    = {Lee, T. D. and McNamee, L. P.},
  title     = {Structure optimization in logic schematic generation},
  booktitle = {Proc. IEEE International Conference on Computer-Aided Design (ICCAD)},
  year      = {1989},
  pages     = {330--333},
  doi       = {10.1109/ICCAD.1989.76964}
}
@inproceedings{lee1992aesthetic,
  author    = {Lee, T. D. and McNamee, L. P.},
  title     = {Aesthetic routing for transistor schematics},
  booktitle = {Proc. IEEE/ACM International Conference on Computer-Aided Design (ICCAD)},
  year      = {1992},
  pages     = {35--38},
  doi       = {10.1109/ICCAD.1992.279400},
  note      = {Crossref lists surnames only; initials as in the 1989 paper}
}
@article{swinkels1990expert,
  author  = {Swinkels, G. M. and Hafer, L.},
  title   = {Schematic generation with an expert system},
  journal = {IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  volume  = {9},
  number  = {12},
  pages   = {1289--1306},
  year    = {1990},
  doi     = {10.1109/43.62774}
}
@article{jehng1991asg,
  author  = {Jehng, Yeu-Shen and Chen, Liang-Gee and Parng, Tai-Ming},
  title   = {{ASG}: Automatic schematic generator},
  journal = {Integration, the VLSI Journal},
  volume  = {11},
  number  = {1},
  pages   = {11--27},
  year    = {1991},
  doi     = {10.1016/0167-9260(91)90004-5}
}
@inproceedings{naveen1992n2s,
  author    = {Naveen, B. and Savargaonkar, A. and Raghunathan, K. S.},
  title     = {{N2S}: An Automatic Netlist to Schematic generator},
  booktitle = {Proc. 5th International Conference on VLSI Design},
  year      = {1992},
  pages     = {263--267},
  doi       = {10.1109/ICVD.1992.658059}
}
@article{naveen1993netlist,
  author  = {Naveen, B. and Raghunathan, K. S.},
  title   = {An automatic netlist-to-schematic generator},
  journal = {IEEE Design \& Test of Computers},
  volume  = {10},
  number  = {1},
  pages   = {36--41},
  year    = {1993},
  doi     = {10.1109/54.199803}
}
@article{frezza1993spar,
  author  = {Frezza, S. T. and Levitan, S. P.},
  title   = {{SPAR}: a schematic place and route system},
  journal = {IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems},
  volume  = {12},
  number  = {7},
  pages   = {956--973},
  year    = {1993},
  doi     = {10.1109/43.238032}
}
@inproceedings{arsintescu1996analog,
  author    = {Arsintescu, B. G.},
  title     = {A method for analog circuits visualization},
  booktitle = {Proc. International Conference on Computer Design (ICCD)},
  year      = {1996},
  pages     = {454--459},
  doi       = {10.1109/ICCD.1996.563593}
}
@inproceedings{kim2000righttopologizer,
  author    = {Kim, Nam-Hoon and Kim, Kyo-Sun and Choi, Kyu-Myung and Kong, Jeong-Taek},
  title     = {{RightTopologizer}: an efficient schematic generator for multi-level optimization},
  booktitle = {Proc. 13th Annual IEEE International ASIC/SOC Conference},
  year      = {2000},
  pages     = {387--391},
  doi       = {10.1109/ASIC.2000.880769}
}
@inproceedings{wu2009analogschematic,
  author    = {Wu, Yuping},
  title     = {Novel method of analog circuit schematic synthesis},
  booktitle = {Proc. IEEE 8th International Conference on ASIC (ASICON)},
  year      = {2009},
  pages     = {1209--1212},
  doi       = {10.1109/ASICON.2009.5351191}
}
@article{hayes2022lcapy,
  author  = {Hayes, Michael},
  title   = {Lcapy: symbolic linear circuit analysis with {Python}},
  journal = {PeerJ Computer Science},
  volume  = {8},
  pages   = {e875},
  year    = {2022},
  doi     = {10.7717/peerj-cs.875}
}
@misc{luo2026schgen,
  author        = {Luo, Qinpei and Ma, Ruichun and Zhang, Xinyu and Qiu, Lili},
  title         = {{SchGen}: {PCB} Schematic Generation with Semantic-Grounded Code Representations},
  year          = {2026},
  eprint        = {2605.30345},
  archivePrefix = {arXiv}
}
@misc{zou2026pcbschemagen,
  author        = {Zou, Huanghaohe and Han, Peng and Nazerian, Emad and Zhang, Mafu and Guo, Zhicheng and Huang, Alex Q.},
  title         = {{PCBSchemaGen}: Reward-Guided {LLM} Code Synthesis for Printed Circuit Boards ({PCB}) Schematic Design with Structured Verification},
  year          = {2026},
  eprint        = {2602.00510},
  archivePrefix = {arXiv},
  note          = {v2, Jun. 2026}
}
@misc{king2026pcbgpt,
  author        = {King, Tobias and Kehrberg, Steven and Beigl, Michael and R{\"o}ddiger, Tobias},
  title         = {{pcbGPT}: Automatic {PCB} Schematic Synthesis from Natural Language Requirements},
  year          = {2026},
  eprint        = {2606.01188},
  archivePrefix = {arXiv}
}
@misc{alhasan2026circuitlm,
  author        = {Al Hasan, Khandakar Shakib and Raiyan, Syed Rifat and Alvee, Hasin Mahtab and Sadik, Wahid},
  title         = {{CircuitLM}: A Multi-Agent {LLM}-Aided Design Framework for Generating Circuit Schematics from Natural Language Prompts},
  year          = {2026},
  eprint        = {2601.04505},
  archivePrefix = {arXiv}
}
@misc{kulkarni2026multmodlm,
  author        = {Kulkarni, Dhruv and Pudukotai Dinkarrao, Sai Manoj},
  note          = {Surname spelled as on the arXiv listing},
  title         = {{MultModLM}: A multi-modal benchmark for Large-Language Model based hardware schematic generation},
  year          = {2026},
  eprint        = {2606.27666},
  archivePrefix = {arXiv}
}
@misc{qiu2026hwebench,
  author        = {Qiu, Weibo and Xiao, Yinhao and Pan, Runyu},
  title         = {{HWE-Bench}: Can Language Models Perform Board-level Schematic Designs?},
  year          = {2026},
  eprint        = {2603.18102},
  archivePrefix = {arXiv}
}
@inproceedings{tao2024amsnet,
  author    = {Tao, Zhuofu and Shi, Yichen and Huo, Yiru and Ye, Rui and Li, Zonghang and Huang, Li and Wu, Chen and Bai, Na and Yu, Zhiping and Lin, Ting-Jung and He, Lei},
  title     = {{AMSNet}: Netlist Dataset for {AMS} Circuits},
  booktitle = {Proc. IEEE LLM Aided Design Workshop (LAD)},
  year      = {2024},
  pages     = {1--5},
  doi       = {10.1109/LAD62341.2024.10691781}
}
@inproceedings{shi2025amsnet2,
  author    = {Shi, Yichen and Tao, Zhuofu and Gao, Yuhao and Huang, Li and Wang, Hongyang and Yu, Zhiping and Lin, Ting-Jung and He, Lei},
  title     = {{AMSnet} 2.0: A Large {AMS} Database with {AI} Segmentation for Net Detection},
  booktitle = {Proc. IEEE International Conference on LLM-Aided Design (ICLAD)},
  year      = {2025},
  pages     = {242--248},
  doi       = {10.1109/ICLAD65226.2025.00014}
}
@misc{bhandari2024masalachai,
  author        = {Bhandari, Jitendra and Bhat, Vineet and He, Yuheng and Rahmani, Hamed and Garg, Siddharth and Karri, Ramesh},
  title         = {{Masala-CHAI}: A Large-Scale {SPICE} Netlist Dataset for Analog Circuits by Harnessing {AI}},
  year          = {2024},
  eprint        = {2411.14299},
  archivePrefix = {arXiv},
  note          = {v5, Mar. 2025}
}
@inproceedings{xu2025image2net,
  author    = {Xu, Haohang and Liu, Chengjie and Wang, Qihang and Huang, Wenhao and Xu, Yongjian and Chen, Weiyu and Peng, Anlan and Li, Zhijun and Li, Bo and Qi, Lei and Yang, Jun and Du, Yuan and Du, Li},
  title     = {{Image2Net}: Datasets, Benchmark and Hybrid Framework to Convert Analog Circuit Diagrams into Netlists},
  booktitle = {Proc. International Symposium of Electronics Design Automation (ISEDA)},
  year      = {2025},
  pages     = {807--816},
  doi       = {10.1109/ISEDA65950.2025.11100581}
}
@inproceedings{huang2025netlistify,
  author    = {Huang, Chun-Yen and Chen, Hsuan-I and Ho, Hao-Wen and Kang, Pei-Hsin and Lin, Mark Po-Hung and Liu, Wen-Hao and Ren, Haoxing},
  title     = {Netlistify: Transforming Circuit Schematics into Netlists with Deep Learning},
  booktitle = {Proc. ACM/IEEE 7th Symposium on Machine Learning for CAD (MLCAD)},
  year      = {2025},
  pages     = {1--8},
  doi       = {10.1109/MLCAD65511.2025.11189145}
}
@inproceedings{aldowaish2026sina,
  author    = {Aldowaish, Saoud and Karumanchi, Yashwanth and Chiang, Kai-Chen and Noorzad, Soroosh and Fayazi, Morteza},
  title     = {{SINA}: A Circuit Schematic Image-to-Netlist Generator Using Artificial Intelligence},
  booktitle = {Proc. Design, Automation \& Test in Europe Conference (DATE)},
  year      = {2026},
  pages     = {1--3},
  doi       = {10.23919/DATE69613.2026.11539285}
}
@misc{aldowaish2026sinafull,
  author        = {Aldowaish, Saoud and Karumanchi, Yashwanth and Chiang, Kai-Chen and Habib, Mohammed Ayman and Murphy, Finn and Cao, Rishen and Fayazi, Morteza},
  title         = {{SINA}: A Fully Automated Circuit Schematic Image to Netlist Generator Using Artificial Intelligence},
  year          = {2026},
  eprint        = {2607.01609},
  archivePrefix = {arXiv}
}
@misc{huang2026pcbnet,
  author        = {Huang, Zhen and others},
  title         = {{PCBnet}: A Dataset and Automatic Construction of {SPICE} Netlists from Schematic Images},
  year          = {2026},
  eprint        = {2608.27923},
  archivePrefix = {arXiv},
  note          = {Accepted at IEEE ICLAD 2026; 18 authors incl. T.-J. Lin and L. He}
}
@misc{qin2026analogmaster,
  author        = {Qin, Xian Rong and Zhang, Yong and Hu, Ying and Su, Tao and Jia, Bo-Wen and Xu, Ning},
  title         = {{AnalogMaster}: Large Language Model-based Automated Analog {IC} Design Framework from Image to Layout},
  year          = {2026},
  eprint        = {2604.20916},
  archivePrefix = {arXiv}
}
@misc{bayer2024modular,
  author        = {Bayer, Johannes and van Waveren, Leo and Dengel, Andreas},
  title         = {Modular Graph Extraction for Handwritten Circuit Diagram Images},
  year          = {2024},
  eprint        = {2402.11093},
  archivePrefix = {arXiv}
}
@article{kieffer2016hola,
  author  = {Kieffer, Steve and Dwyer, Tim and Marriott, Kim and Wybrow, Michael},
  title   = {{HOLA}: Human-like Orthogonal Network Layout},
  journal = {IEEE Transactions on Visualization and Computer Graphics},
  volume  = {22},
  number  = {1},
  pages   = {349--358},
  year    = {2016},
  doi     = {10.1109/TVCG.2015.2467451}
}
@article{dwyer2009usergenerated,
  author  = {Dwyer, Tim and Lee, Bongshin and Fisher, Danyel and Quinn, Kori Inkpen and Isenberg, Petra and Robertson, George and North, Chris},
  title   = {A Comparison of User-Generated and Automatic Graph Layouts},
  journal = {IEEE Transactions on Visualization and Computer Graphics},
  volume  = {15},
  number  = {6},
  pages   = {961--968},
  year    = {2009},
  doi     = {10.1109/TVCG.2009.109}
}
@article{purchase2012users,
  author  = {Purchase, H. C. and Pilcher, C. and Plimmer, B.},
  title   = {Graph Drawing Aesthetics---Created by Users, Not Algorithms},
  journal = {IEEE Transactions on Visualization and Computer Graphics},
  volume  = {18},
  number  = {1},
  pages   = {81--92},
  year    = {2012},
  doi     = {10.1109/TVCG.2010.269}
}
@article{vanham2008perceptual,
  author  = {van Ham, Frank and Rogowitz, Bernice},
  title   = {Perceptual Organization in User-Generated Graph Layouts},
  journal = {IEEE Transactions on Visualization and Computer Graphics},
  volume  = {14},
  number  = {6},
  pages   = {1333--1339},
  year    = {2008},
  doi     = {10.1109/TVCG.2008.155}
}
@article{wang2020deepdrawing,
  author  = {Wang, Yong and Jin, Zhihua and Wang, Qianwen and Cui, Weiwei and Ma, Tengfei and Qu, Huamin},
  title   = {{DeepDrawing}: A Deep Learning Approach to Graph Drawing},
  journal = {IEEE Transactions on Visualization and Computer Graphics},
  year    = {2020},
  doi     = {10.1109/TVCG.2019.2934798},
  note    = {IEEE VIS 2019; volume/pages not re-verified}
}
@article{kwon2020deepgenerative,
  author  = {Kwon, Oh-Hyun and Ma, Kwan-Liu},
  title   = {A Deep Generative Model for Graph Layout},
  journal = {IEEE Transactions on Visualization and Computer Graphics},
  volume  = {26},
  number  = {1},
  pages   = {665--675},
  year    = {2020},
  doi     = {10.1109/TVCG.2019.2934396}
}
@inproceedings{sponemann2010port,
  author    = {Sp{\"o}nemann, Miro and Fuhrmann, Hauke and von Hanxleden, Reinhard and Mutzel, Petra},
  title     = {Port Constraints in Hierarchical Layout of Data Flow Diagrams},
  booktitle = {Graph Drawing (GD 2009)},
  series    = {LNCS},
  volume    = {5849},
  pages     = {135--146},
  year      = {2010},
  doi       = {10.1007/978-3-642-11805-0_14}
}
@inproceedings{klauske2012dataflow,
  author    = {Klauske, Lars Kristian and Schulze, Christoph Daniel and Sp{\"o}nemann, Miro and von Hanxleden, Reinhard},
  title     = {Improved Layout for Data Flow Diagrams with Port Constraints},
  booktitle = {Diagrammatic Representation and Inference (Diagrams 2012)},
  series    = {LNCS},
  volume    = {7352},
  pages     = {65--79},
  year      = {2012},
  doi       = {10.1007/978-3-642-31223-6_11}
}
@article{schulze2014layered,
  author  = {Schulze, Christoph Daniel and Sp{\"o}nemann, Miro and von Hanxleden, Reinhard},
  title   = {Drawing layered graphs with port constraints},
  journal = {Journal of Visual Languages \& Computing},
  volume  = {25},
  number  = {2},
  pages   = {89--106},
  year    = {2014},
  doi     = {10.1016/j.jvlc.2013.11.005}
}
@inproceedings{ruegg2014stress,
  author    = {R{\"u}egg, Ulf and Kieffer, Steve and Dwyer, Tim and Marriott, Kim and Wybrow, Michael},
  title     = {Stress-Minimizing Orthogonal Layout of Data Flow Diagrams with Ports},
  booktitle = {Graph Drawing (GD 2014)},
  series    = {LNCS},
  pages     = {319--330},
  year      = {2014},
  doi       = {10.1007/978-3-662-45803-7_27}
}
@inproceedings{ellson2002graphviz,
  author    = {Ellson, John and Gansner, Emden and Koutsofios, Lefteris and North, Stephen C. and Woodhull, Gordon},
  title     = {Graphviz---Open Source Graph Drawing Tools},
  booktitle = {Graph Drawing (GD 2001)},
  series    = {LNCS},
  volume    = {2265},
  pages     = {483--484},
  year      = {2002},
  doi       = {10.1007/3-540-45848-4_57}
}
@article{wang2004ssim,
  author  = {Wang, Zhou and Bovik, Alan C. and Sheikh, Hamid R. and Simoncelli, Eero P.},
  title   = {Image quality assessment: from error visibility to structural similarity},
  journal = {IEEE Transactions on Image Processing},
  volume  = {13},
  number  = {4},
  pages   = {600--612},
  year    = {2004},
  doi     = {10.1109/TIP.2003.819861}
}
@inproceedings{belouadi2024detikzify,
  author    = {Belouadi, Jonas and Ponzetto, Simone Paolo and Eger, Steffen},
  title     = {{DeTikZify}: Synthesizing Graphics Programs for Scientific Figures and Sketches with {TikZ}},
  booktitle = {Advances in Neural Information Processing Systems 37 (NeurIPS)},
  year      = {2024},
  pages     = {85074--85108},
  doi       = {10.52202/079017-2701}
}
@misc{bo2026diagrammmu,
  author        = {Bo, Weihao and Zhang, Shan and Sun, Yanpeng and others},
  title         = {{Diagram-MMU}: A Multi-Modal Benchmark for Scientific Diagrams},
  year          = {2026},
  eprint        = {2608.12262},
  archivePrefix = {arXiv}
}
@inproceedings{liang2025diagrameval,
  author    = {Liang, Chumeng and You, Jiaxuan},
  title     = {{DiagramEval}: Evaluating {LLM}-Generated Diagrams via Graphs},
  booktitle = {Proc. Conference on Empirical Methods in Natural Language Processing (EMNLP)},
  year      = {2025},
  note      = {arXiv:2510.25761}
}
@misc{zhang2026sciflow,
  author        = {Zhang, Tong and Lin, Honglin and Liu, Zhou and Chen, Chong and Zhang, Wentao},
  title         = {{SciFlow-Bench}: Evaluating Structure-Aware Scientific Diagram Generation via Inverse Parsing},
  year          = {2026},
  eprint        = {2602.09809},
  archivePrefix = {arXiv}
}
@inproceedings{cui2025drawwiththought,
  author    = {Cui, Zhiqing and Yuan, Jiahao and Wang, Hanqing and Li, Yanshu and Du, Chenxu and Ding, Zhenglong},
  title     = {Draw with Thought: Unleashing Multimodal Reasoning for Scientific Diagram Generation},
  booktitle = {Proc. 33rd ACM International Conference on Multimedia (MM)},
  year      = {2025},
  note      = {arXiv:2504.09479}
}
@article{said2023completion,
  author  = {Said, Anwar and Shabbir, Mudassir and Broll, Brian and Abbas, Waseem and V{\"o}lgyesi, Peter and Koutsoukos, Xenofon},
  title   = {Circuit design completion using graph neural networks},
  journal = {Neural Computing and Applications},
  volume  = {35},
  number  = {16},
  pages   = {12145--12157},
  year    = {2023},
  doi     = {10.1007/s00521-023-08346-x}
}
```
