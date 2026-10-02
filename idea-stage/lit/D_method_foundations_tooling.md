# D. Method Foundations and Tooling for Netlist-to-Analog-Schematic (DAC idea stage)

Compiled 2026-10-02. Scope: technical foundations for a pipeline that goes SPICE netlist → analog block recognition → LLM placement plan → constraint-solver legalization → orthogonal routing → connectivity verification → VLM critique and refinement, with output as editable draw.io XML (electrical shape library) rendered to PNG/SVG.

**Verification legend**
- **[V]**: checked in this session against the primary page, the arXiv abstract or HTML, the publisher listing, or the source code or repo itself.
- **[V-meta]**: bibliographic metadata confirmed by search results (publisher, DBLP or the institutional page), but the paper body was not read.
- **UNVERIFIED**: from memory, or a reasonable inference that has not been checked. Confirm it before citing.

---

## 0. Executive summary: what matters for the paper

1. **Direct competitors exist, and connectivity correctness is not a novelty claim on its own.**
   - **Weave** (Gulgonul, arXiv 2607.03835, Jul 2026) [V]. A deterministic pipeline: SPICE → elkjs layered (Sugiyama) layout → LTspice `.asc`, with a round-trip, net-for-net connectivity verifier.
     - Circuits-LTSpice (117 circuits): **100% compile and 100% verified connectivity**.
     - Analog Devices LTspice demo set (3,460 circuits): 88.4% in the paper abstract, 89.6% in the repo `cli/BENCHMARK.md` [V].
   - **Schemato** (Sony AI, MLCAD 2025) [V]. Fine-tuned Llama-3.1-8B producing `.asc`: 76% compile success, GED similarity about 0.35, and degrades past 5 components.
   - **EEschematic** (U. Edinburgh, arXiv 2510.17002) [V]. An MLLM agent (Gemini 2.0 Flash) with Visual Chain-of-Thought and a JSON schematic. Tested on only 3 circuits (inverter, 5T-OTA, telescopic cascode), and it still shows connectivity errors.
   - **Hsu & Lin, MLCAD 2022** [V]. Building-block classification plus RL placement, with maze routing that minimizes bends and crossings. Patented by AnaGlobe as US 12,475,291 B2 (granted 2025-11-18) [V].
   - **Industrial patents** [V]: Cadence US 7,917,877 and Mentor/Siemens US 8,504,953 (analog schematic generation with templates, power-top/ground-bottom, current-flow ordering).
   - **Implication.** The contribution must be (a) analog-convention readability (rows, PMOS over NMOS, mirrored differential halves, block grouping, left-to-right signal flow), measured with explicit metrics and a human or VLM study, (b) editable draw.io output, and (c) a *verified* LLM+solver+VLM loop that matches Weave's 100% connectivity while beating it on readability. Weave and Schemato's Circuits-LTSpice 117-circuit set is the natural shared benchmark.
2. **Recognition.** ALIGN's open primitive library (`align/config/basic_template.sp`, BSD-3) already encodes analog primitives together with their symmetry annotations [V]. It is reusable as a template set for exact subgraph matching. Use GANA/GNN or LLM approaches only for higher-level blocks. LLM-only subcircuit identification drops to F1 = 0.31 on complex blocks (GENIE-ASI) [V].
3. **Layout.** ELK Layered gives orthogonal routing with fixed-position ports [V], but has no symmetry constraint. `layerChoiceConstraint` is only honored by the interactive visitor [V], so use partitioning, model order, and a separate solver for rows and symmetry.
4. **LLMs and VLMs are weak at coordinates and fine geometry**:
   - VLMs miscount line intersections and overlaps [V].
   - Even GPT-5 correlates only 0.428 with experts on chart quality [V].
   - So the LLM should output a *discrete, relational plan* that a solver turns into coordinates. Compute crossings, bends, and overlaps exactly in code, and use the VLM for holistic and convention critique.
5. **Tooling recipe (draw.io).** Shape styles and pin coordinates were extracted from jgraph/drawio source (Section 4.2) [V]. Headless export: `xvfb-run -a drawio --no-sandbox -x -f png -s 2 -o out.png in.drawio`, or the Docker image `rlespinasse/drawio-desktop-headless` [V].

---

## 1. Analog structure recognition and constraint annotation

### 1.1 Key references

| # | Reference | Venue/year | URL / code | Notes for us |
|---|---|---|---|---|
| R1 | K. Kunal et al., **GANA: Graph Convolutional Network Based Automated Netlist Annotation for Analog Circuits** | DATE 2020 [V] | https://past.date-conference.com/proceedings-archive/2020/html/0921.html ; data: https://github.com/kkunal1408/GANA_circuit_data [V] | GCN for upper-hierarchy blocks (OTA, LNA, mixer, oscillator, BPF); graph-based exact matching for low-level primitives; detects symmetry/matching as a by-product. |
| R2 | K. Kunal et al., **GNN-Based Hierarchical Annotation for Analog Circuits** | IEEE TCAD 42:2801–2814, 2023 [V-meta] | https://neurospin.umn.edu/gnn-based-hierarchical-annotation-analog-circuits | Journal extension of GANA. |
| R3 | K. Kunal et al., **ALIGN: Open-source analog layout automation from the ground up** (DAC 2019); **ALIGN: A System for Automating Analog Layout** | DAC 2019 (UNVERIFIED exact title); IEEE D&T 2021 / arXiv 2008.10682 [V] | https://arxiv.org/abs/2008.10682 ; code: https://github.com/ALIGN-analoglayout/ALIGN-public (BSD-3-Clause, active, pushed 2026-09) [V] | Unannotated SPICE → hierarchy plus constraints. **Primitive library with constraint pragmas** (see 1.2). |
| R4 | K. Kunal et al., **A general approach for identifying hierarchical symmetry constraints for analog circuit layout** | ICCAD 2020 [V-meta] | https://arxiv.org/abs/2010.00051 | Hierarchical, multi-axis symmetry detection; approximate matching via a GNN-based GED estimate; tested on op-amps, ADCs, equalizers, LNAs. |
| R5 | M. Liu et al., **S3DET: Detecting System Symmetry Constraints for Analog Circuits with Graph Similarity** | ASP-DAC 2020 [V-meta] | https://par.nsf.gov/biblio/10192506 | Spectral graph analysis plus centrality; 88.3% accuracy, <1.1% false alarm (system-level). |
| R6 | H. Chen, K. Zhu, M. Liu, X. Tang, N. Sun, D. Z. Pan, **Universal Symmetry Constraint Extraction for AMS Circuits with Graph Neural Networks** | DAC 2021 [V-meta] | https://par.nsf.gov/biblio/10271640 | Unsupervised GNN; both system- and device-level symmetry. |
| R7 | Q. Xu et al., **Graph Attention-Based Symmetry Constraint Extraction for Analog Circuits** | IEEE TCAS-I 2024 [V] | https://arxiv.org/abs/2312.14405 | Device-level, GAT-based. |
| R8 | T. Massier, H. Graeb, U. Schlichtmann, **The Sizing Rules Method for CMOS and Bipolar Analog Integrated Circuit Synthesis** | IEEE TCAD 2008 [V-meta] | https://mediatum.ub.tum.de/ (TUM) | Hierarchical library of **transistor-pair groups** (current mirror, differential pair, cascode, level shifter…) plus an automatic recognition procedure. A canonical rule-based taxonomy to cite for block types. |
| R9 | M. Eick, M. Strasser, K. Lu, U. Schlichtmann, H. Graeb, **Comprehensive Generation of Hierarchical Placement Rules for Analog Integrated Circuits** | IEEE TCAD 30(2):180–193, 2011 [V-meta] | https://portal.fis.tum.de/en/publications/comprehensive-generation-of-hierarchical-placement-rules-for-anal/ | Structural signal-flow graph gives 5 types of proximity, matching, and symmetry constraints plus a hierarchical grouping. **Closest classic analogue of "constraint annotation for placement"**, reusable for schematic rows and symmetry. |
| R10 | M. Ohlrich, C. Ebeling et al., **SubGemini: Identifying SubCircuits using a Fast Subgraph Isomorphism Algorithm** | DAC 1993 [V-meta] | https://lamarr.ece.uw.edu/research/ssrl/download/FROSTY/design/data/subgemini.pdf | Classic transistor-level subgraph isomorphism. Near-linear in practice. |
| R11 | P. Pham, A. Venkitaraman, … R. Wille, **GENIE-ASI: Generative Instruction and Executable Code for Analog Subcircuit Identification** | MLCAD 2025 [V] (Sony AI blog) | https://arxiv.org/abs/2508.19393 | Training-free LLM writes Python matchers. Benchmark of 300 op-amp netlists (9–46 transistors) from ACST. **F1 = 1.0 simple / 0.81 moderate / 0.31 complex.** Use as evidence that LLMs should *assist*, not replace, exact matching. |
| R12 | Y. Lai et al., **AnalogCoder: Analog Circuit Design via Training-Free Code Generation** | AAAI 2025 [V] | https://github.com/laiyao1/AnalogCoder (MIT) [V] | LLM agent generating PySpice; reusable sub-circuit library. Source of benchmark netlists. |
| R13 | J. Bhandari et al., **Masala-CHAI: A Large-Scale SPICE Netlist Dataset for Analog Circuits by Harnessing AI** (v1 title: Auto-SPICE) | arXiv 2411.14299 v5, Mar 2025 [V]; venue UNVERIFIED | https://masala-chai-llm.github.io/ | 7,500 schematics from 10 textbooks. YOLOv8 components plus Hough line nets. GED-based netlist similarity (Section 5). |
| R14 | Z. Tao et al. (UNVERIFIED authors), **AMSNet: Netlist Dataset for AMS Circuits** | IEEE LAD 2024 [V] | https://arxiv.org/abs/2405.09045 | Schematic↔netlist pairs; follow-up AMSnet-KG. |
| R15 | **AMSbench: A Comprehensive Benchmark for Evaluating MLLM Capabilities in AMS Circuits** | arXiv 2505.24138, 2025 [V] | https://arxiv.org/abs/2505.24138 | About 8k questions (perception 6k, analysis 2k, design 68). MLLMs are weak on schematic perception. |
| R16 | **CIRCUIT: A Benchmark for Circuit Interpretation and Reasoning Capabilities of LLMs** | arXiv 2502.07980, 2025 [V-meta] | https://arxiv.org/abs/2502.07980 | Topology understanding from diagrams and netlists. |
| R17 | J. Ma et al., **NetlistBench: Evaluating LLM Reliability in SPICE Netlist Recognition and Manipulation** | MLCAD 2026 [V] | https://arxiv.org/abs/2608.12197 | 2,342 cases. Adding devices 41–83%; **equivalence judgments 49–90%**. Reasoning does not eliminate structure-preservation failures. Strong motivation for code-level verification. |

### 1.2 Practical: ALIGN primitive library as a ready-made template set [V]

`https://raw.githubusercontent.com/ALIGN-analoglayout/ALIGN-public/master/align/config/basic_template.sp` contains SPICE subcircuit templates with constraint pragmas. Examples (verbatim port lists):
- `NMOS_4T D G S B`, `CAP_2T`, `RES_2T`
- `DCL_NMOS D S B`: diode-connected load
- `SCM_NMOS DA DB S`: simple current mirror, `M1 DA DA S S` / `M2 DB DA S S`
- `CMC_NMOS DA DB G S`: common-gate/common-source pair
- `CMC_S_NMOS DA DB SA SB G`
- `DP_NMOS DA DB GA GB S`: differential pair
- `CCP_NMOS DA DB S`: cross-coupled pair
- `LS_S_NMOS_B …`: level shifter
- PMOS duals of all the above

The symmetric ones carry annotations such as:

```
.subckt DP_NMOS  DA DB GA GB S
* @: SymmetricBlocks(pairs=[['M1','M2']], direction='V')
* @: SymmetricNets(net1='DA',net2='DB',  direction='V')
M1 DA GA S S NMOS w=w l=90n
M2 DB GB S S NMOS w=w l=90n
```

Practical use:
- Port these templates into `networkx` pattern graphs and run VF2 monomorphism on the pin-gadget graph (Section 5). That yields block instances plus symmetric device and net pairs, which directly seed the schematic constraints: mirror axis, same row, mirrored orientation (`flipH=1` on one half).
- Then add higher-level patterns (cascode stacks, tail source, active load = current mirror on the differential pair's drains, 5T-OTA, folded cascode) by composition, following the sizing-rules hierarchy [R8].
- Interpretive gloss (UNVERIFIED as official ALIGN semantics): SCM = simple current mirror, CMC = common-mode/common-gate-connected pair, CCP = cross-coupled pair, DCL = diode-connected load, LS = level shifter.

---

## 2. Schematic and graph drawing foundations

### 2.1 Layered (Sugiyama) layout, ELK, netlistsvg, Graphviz

| Reference | Venue/year | URL | Notes |
|---|---|---|---|
| K. Sugiyama, S. Tagawa, M. Toda, **Methods for Visual Understanding of Hierarchical System Structures** | IEEE Trans. SMC 11(2):109–125, 1981 [V-meta] | https://en.wikipedia.org/wiki/Kozo_Sugiyama | Layer assignment → crossing minimization → coordinate assignment. |
| E. R. Gansner, E. Koutsofios, S. C. North, K.-P. Vo, **A Technique for Drawing Directed Graphs** | IEEE TSE 19(3):214–230, 1993 [V-meta] | (Graphviz `dot`) | Network-simplex layering and coordinates. |
| U. Brandes, B. Köpf, **Fast and Simple Horizontal Coordinate Assignment** | GD 2001, LNCS 2265:31–44 (2002) [V-meta]; Erratum arXiv 2008.01252 (2020) [V-meta] | https://doi.org/10.1007/3-540-45848-4_3 | ELK's default node placement (`BRANDES_KOEPF`). |
| C. D. Schulze, M. Spönemann, R. von Hanxleden, **Drawing Layered Graphs with Port Constraints** | JVLC 25(2):89–106, 2014 [V-meta] | https://rtsys.informatik.uni-kiel.de/~biblio/downloads/papers/jvlc13.pdf | **Core citation for terminal-accurate (port-based) layered layout = KLay/ELK Layered.** |
| ELK (Eclipse Layout Kernel) Layered reference | docs [V] | https://eclipse.dev/elk/reference/algorithms/org-eclipse-elk-layered.html ; elkjs: https://github.com/kieler/elkjs (EPL) | See option list below. |
| **netlistsvg** (N. Turley) | GitHub, MIT [V] | https://github.com/nturley/netlistsvg | Yosys-JSON → SVG via elkjs. Has an **analog skin** (`lib/analog.svg`) [V]. |
| Graphviz `splines=ortho` | docs/forum [V] | https://graphviz.org/docs/attrs/headport/ ; https://forum.graphviz.org/t/ortho-edges-and-ports-a-partial-work-around/1937 | **Ortho routing does not honor ports** (known limitation; a gvpr workaround exists). Weak baseline for pin-accurate schematics. |

**ELK option IDs that matter** [V, from the eclipse.dev reference pages]:
- `org.eclipse.elk.algorithm = layered`
- `org.eclipse.elk.direction` (`DOWN` = VDD→GND current flow; `RIGHT` = signal flow)
- `org.eclipse.elk.edgeRouting = ORTHOGONAL` (default for layered)
- `org.eclipse.elk.portConstraints`, with values `UNDEFINED | FREE | FIXED_SIDE | FIXED_ORDER | FIXED_RATIO | FIXED_POS`. **Use `FIXED_POS` so ports equal the symbol's pin coordinates.**
- `org.eclipse.elk.layered.layering.strategy` (default `NETWORK_SIMPLEX`)
- `org.eclipse.elk.layered.crossingMinimization.strategy` (default `LAYER_SWEEP`)
- `org.eclipse.elk.layered.nodePlacement.strategy` (default `BRANDES_KOEPF`)
- `org.eclipse.elk.layered.layering.layerConstraint` (FIRST/LAST etc.)
- `org.eclipse.elk.layered.considerModelOrder.strategy`: keep the LLM's left-to-right order
- `org.eclipse.elk.partitioning.activate` with `org.eclipse.elk.partitioning.partition` (Integer, nodes): "Nodes with lower partition IDs will appear to the left of nodes with higher partition IDs" in the layout direction. **This is how to force VDD-row < PMOS-row < NMOS-row < GND-row ordering with `direction=DOWN`.**
- Caveat: `org.eclipse.elk.layered.layering.layerChoiceConstraint` and `…crossingMinimization.positionChoiceConstraint` are **"only evaluated as part of the InteractiveLayeredGraphVisitor"**, not in default configurations [V]. Do not rely on them in elkjs.
- ELK also lists **Libavoid** (`org.eclipse.elk.alg.libavoid`) as an external integration [V].
- ELK has **no symmetry constraint**. Symmetry must come from a post-solver.

**netlistsvg analog skin** [V, from `lib/analog.svg`]:
- Cell types: `r_h/r_v`, `c_h/c_v`, `l_h/l_v`, `v`, `i`, `d_h/d_v` (+ Schottky, LED), `q_npn`, `q_pnp`, `op`, `xtal`, `transformer_1p_1s`, `vcc`, `vee`, `gnd`, `generic`.
- Skin `s:layoutEngine` sets `org.eclipse.elk.direction="DOWN"`, `spacing.nodeNode=35`, `nodeNodeBetweenLayers=5`.
- **No MOSFET symbols in the default analog skin.** A custom skin is needed to use it as a baseline for CMOS analog. Input is Yosys-style JSON (cells, ports, connections).
- Last push 2024-01 (low maintenance) [V].

### 2.2 Classical and recent automatic schematic generation

| Reference | Venue/year | URL | Notes |
|---|---|---|---|
| A. Arya et al., **Automatic Generation of Digital System Schematic Diagrams** | DAC 1985, paper 24.4 [V-meta] | (cited in US 5,164,908) | Early digital schematic generator. |
| J. A. Rowson, **Integrated circuit placement method using netlist and predetermined ordering constraints to produce a human readable IC schematic diagram** | US 5,187,784 (VLSI Technology), filed 1989, granted 1993 [V] | https://patents.google.com/patent/US5187784A/en | Min-cut placement with **ordering-constraint penalties** (left-to-right flow, proximity, fewer crossings). A precedent for "constraints for readability". |
| Cadence: B. Singh, D. O'Riordan et al., **System and method for circuit schematic generation** | US 7,917,877 B2, filed 2008, granted 2011 [V] | https://patents.google.com/patent/US7917877B2/en | Analog schematics are "typically hand-drawn and optimized for ease of interpretation". Template recognition of current mirrors, differential pairs, and Darlingtons with placement and orientation. Power nets to top ports, ground to bottom. |
| Mentor/Siemens: B. Garg, R. Sehgal, A. Singh, **Schematic generation visualization aid for netlists comprising analog circuits** | US 8,504,953 B2, prio. 2008, granted 2013 [V] | https://patents.google.com/patent/US8504953B2/en | Recursive grouping into known circuits. Drain/source flipping to conventions. DFS column assignment plus min-cut/simplex vertical leveling. Components ordered "top to bottom based upon current flow from power to ground". |
| H.-Y. Hsu, M. P.-H. Lin, **Automatic Analog Schematic Diagram Generation based on Building Block Classification and Reinforcement Learning** | MLCAD 2022, pp. 43–48, DOI 10.1145/3551901.3556486 [V] | https://scholar.nycu.edu.tw/zh/publications/automatic-analog-schematic-diagram-generation-based-on-building-b/ | **Most relevant academic prior work.** Building-block classification (vertical/horizontal/2-D alignment types), current-flow device leveling, PPO refinement on a checkerboard grid, line-search maze routing. Metrics: **building-block compliance rate, wire bends, net crossings** (plus wirelength). Patent: AnaGlobe **US 12,475,291 B2** (granted 2025-11-18) [V]. |
| R. Matsuo et al. (Sony AI), **Schemato – An LLM for Netlist-to-Schematic Conversion** | MLCAD 2025 [V] | https://arxiv.org/abs/2411.13899 | Llama-3.1-8B + LoRA. About 45k augmented pairs (10,428 filtered from GitHub and LTspice). Output `.asc` (v1 also CircuiTikZ). Metrics: compile success (76% vs 63% for the best pre-trained model), **GED via networkx**, MSSIM, BLEU. Test set: 117 circuits from https://github.com/mick001/Circuits-LTSpice [V]. No public code. Degrades above 5 components. |
| C. Liu, D. Chitnis, **EEschematic: Multimodal-LLM Based AI Agent for Schematic Generation of Analog Circuit** | arXiv 2510.17002, Oct 2025 [V] | https://github.com/eelab-dev/EEschematic (MIT) [V] | Gemini 2.0 Flash. Few-shot with 6 substructures (single cascode, single current source, diode-connected, two-transistor cascode, differential pair, current mirror). Pipeline: LLM placement → algorithmic wiring → VCoT placement and wiring optimization. JSON format. 3 test circuits. "Correctness" = connectivity plus no overlaps; aesthetics rated subjectively. Repo is notebooks and prompts (`netlist_to_schema/*.txt`). |
| S. Gulgonul, **Weave: Verified Netlist-to-Schematic Conversion via Layered Graph Layout** | arXiv 2607.03835, Jul 2026 [V] | https://github.com/senolgulgonul/weave (README says MIT; GitHub API shows no license file) [V] | elkjs layered + pattern handling for feedback, dividers, and supplies. 16-unit grid. Pin table for 5,093 LTspice symbols. Round-trip verifier (MATCH/MISMATCH). CLI: `node weave.js convert|verify|batch` [V]. **Main deterministic baseline.** |
| Korean 1991 "스키메틱 자동생성기의 개발" (Development of an automatic schematic generator), J. KITE-A | 1991 [V-meta] | https://www.koreascience.or.kr/article/JAKO199111920698416.page | 5-stage decomposition: preprocessing, logical placement, pin assignment/improvement, global routing, detailed routing (from search snippet). |

### 2.3 Orthogonal routing (minimize bends and crossings)

| Reference | Venue/year | URL | Notes |
|---|---|---|---|
| C. Y. Lee, **An Algorithm for Path Connections and Its Applications** | IRE Trans. Electronic Computers EC-10(3):346–365, 1961 [V-meta] | https://ieeexplore.ieee.org/document/5219222 | Maze (BFS) routing; explicitly motivated by "wiring diagramming". |
| D. W. Hightower, **A solution to line-routing problems on the continuous plane** | DAC (Design Automation Workshop) 1969 (UNVERIFIED details) | — | Line-search routing (used by Hsu & Lin). |
| T. Yoshimura, E. S. Kuh, **Efficient Algorithms for Channel Routing** | IEEE TCAD CAD-1:25–35, 1982 [V-meta] | https://www2.eecs.berkeley.edu/Pubs/TechRpts/1980/29075.html | Channel routing between placement rows (VDD/PMOS/NMOS/GND rows yield natural channels). |
| R. Tamassia, **On Embedding a Graph in the Grid with the Minimum Number of Bends** | SIAM J. Comput. 16(3):421–444, 1987 [V-meta] | https://doi.org/10.1137/0216030 | Min-cost-flow bend minimization (topology-shape-metrics). |
| M. Wybrow, K. Marriott, P. J. Stuckey, **Orthogonal Connector Routing** | GD 2009, LNCS 5849:219–231 (2010) [V-meta] | https://www.adaptagrams.org/documentation/libavoid.html | Optimal object-avoiding orthogonal routes minimizing length + bends; **libavoid** (C++). Also used by draw.io's MCP `routing:"libavoid"` pass and listed in ELK. |

**Recommendation.** Implement your own grid A* router with cost = length + λ_b·bends + λ_x·crossings + λ_v·(via/junction) penalties. Route nets in priority order (signal nets before bias, symmetric net pairs routed as mirrored pairs). Write the resulting waypoints explicitly into draw.io, so that rendering is deterministic and not re-routed by draw.io (Section 4.1). Use Lee/Hightower/Wybrow as citations and libavoid as a strong routing baseline.

### 2.4 Constraint-based layout: precedents for "LLM plan → solver legalization"

| Reference | Venue/year | URL | Notes |
|---|---|---|---|
| T. Dwyer, Y. Koren, K. Marriott, **IPSep-CoLa: An Incremental Procedure for Separation Constraint Layout of Graphs** | IEEE TVCG 12(5):821–828, 2006 [V-meta] | WebCola: https://github.com/tgdwyer/WebCola (MIT) [V] | Stress majorization subject to separation, alignment, and non-overlap constraints (quadratic programming). |
| J. Hoffswell, A. Borning, J. Heer, **SetCoLa: High-Level Constraints for Graph Layout** | CGF (EuroVis) 2018 [V-meta] | https://idl.uw.edu/papers/setcola | DSL of set-level constraints compiled to WebCola. **A good model for an LLM-emitted constraint DSL.** |
| K. Ye et al. (K. Crane), **Penrose: From Mathematical Notation to Beautiful Diagrams** | SIGGRAPH 2020 (ACM TOG) [V-meta] | https://penrose.cs.cmu.edu/siggraph20 | Substance/Style/Domain DSL → constrained numerical optimization. Diagrams-as-optimization precedent. |
| S. Kieffer, T. Dwyer, K. Marriott, M. Wybrow, **HOLA: Human-like Orthogonal Network Layout** | IEEE TVCG 22(1):349–358, 2016 (InfoVis 2015 Best Paper) [V-meta] | https://ialab.it.monash.edu/~dwyer/papers/hola2015.pdf ; https://github.com/skieffer/hola | User studies first identify the criteria humans use, then the algorithm encodes them. **A methodological template for "convention-following" analog layout.** |

### 2.5 Readability metrics, user studies, and analog drawing conventions

**General graph-drawing aesthetics**

| Reference | Venue/year | URL | Key finding / metric |
|---|---|---|---|
| H. C. Purchase, **Which aesthetic has the greatest effect on human understanding?** | GD 1997, LNCS 1353 [V-meta] | https://eprints.gla.ac.uk/35804 | **Crossings are by far the most important.** Bends and symmetry have lesser effects. Min-angle and orthogonality were not significant (for abstract graphs). |
| H. C. Purchase, **Metrics for graph drawing aesthetics** | JVLC 13(5):501–516, 2002 [V-meta] | https://innovis.cpsc.ucalgary.ca/innovis/uploads/Courses/InformationVisualizationDetails2009/Purchase2002.pdf | Formal normalized metrics for 7 criteria (crossings, bends, symmetry, min angle, orthogonality, edge-length variation, flow direction). **Adopt these definitions directly.** |
| C. Ware, H. Purchase, L. Colpoys, M. McGill, **Cognitive measurements of graph aesthetics** | Information Visualization 1:103–110, 2002 [V-meta] | https://scholars.unh.edu/ccom/977 | After path length, **continuity** (straight paths) and crossings matter most. Relevant to wire tracing. |
| T. Dwyer et al., **A Comparison of User-Generated and Automatic Graph Layouts** | IEEE TVCG 15(6):961–968, 2009 [V-meta] | https://www.lri.fr/~isenberg/publications/papers/Dwyer_2009_ACO.pdf | Best human layouts ≥ algorithms; generic orthogonal layouts were less effective. Motivates domain conventions. |
| E. Welch, S. Kobourov, **Measuring Symmetry in Drawings of Graphs** | CGF 36(3):341–351 (EuroVis 2017) [V-meta] | https://doi.org/10.1111/cgf.13192 | Validated symmetry metrics against human judgments. |
| G. J. Mooney, H. C. Purchase, M. Wybrow, S. G. Kobourov, **The Multi-Dimensional Landscape of Graph Drawing Metrics** | PacificVis 2024 (Best Paper) [V-meta] | https://par.nsf.gov//servlets/purl/10493393 | 10 normalized metrics, correlations and redundancies. Use when choosing a non-redundant metric set. |
| O.-H. Kwon, T. Crnovrsanin, K.-L. Ma, (GLAM implementation) | TVCG 24(1), 2018 [V] | https://github.com/VIDILabs/glam | GPU tool for crosslessness, edge-length CV, min angle, shape-based metrics (straight-line only; adapt for orthogonal polylines). |
| H. Störrle, **On the Impact of Layout Quality to Understanding UML Diagrams: Size Matters** (MODELS 2014); SoSyM 17(1):115–134 (2018 issue) | [V-meta] | https://orbit.dtu.dk/en/publications/on-the-impact-of-layout-quality-to-understanding-uml-diagrams/ | Layout quality and diagram size both affect comprehension of engineering diagrams. Counts "topographic layout flaws". |

**Schematic-specific evidence and conventions**

| Reference | Venue/year | URL | Use |
|---|---|---|---|
| M. M. Burroughs, L. L. Hoag, A. L. Dorris, **An Analysis of First Impression in the Reading of Electrical Schematic Diagrams** | Journal article, Univ. Oklahoma, 1980 [V] | https://shareok.org/handle/11244/25285 | Rare schematic-reading study. Troubleshooters first fixate on elements in branches (not loops), on the diagram exterior, and on active components. |
| M. Petre, **Why Looking Isn't Always Seeing: Readership Skills and Graphical Programming** | CACM 38(6), 1995 [V-meta]; M. Petre, T. Green, JVLC 1993 [V-meta] | https://cacm.acm.org/?p=8532 | Experts rely on **conventions and secondary notation** (layout carrying meaning). The theoretical justification for convention-following. Whether the study used electronics-engineer examples is UNVERIFIED (full text paywalled). |
| P. Horowitz, W. Hill, **How To Draw Schematic Diagrams** (The Art of Electronics, 2nd ed., appendix), mirrored by XCircuit | [V] | https://xcircuit.sourceforge.net/goodschem/goodschem.html | Rules: **dot = connection, no dot = crossing; never 4 wires at one point**; signals left→right; positive voltages top, negative bottom; wires and components horizontal or vertical; use ground and supply symbols instead of routing to rails; leave white space; label everything. |
| Practitioner guides (LCSC, Flux) | web [V] | https://www.lcsc.com/blog/?p=4167 | Inputs left, outputs right, power top, ground bottom, minimize crossings. |
| Analog IC convention, PMOS drawn above NMOS | web / course pages [V-meta] | https://siue.edu/~gengel/ece484LabMaterial/con_pnmos.htm | Plus the Cadence/Mentor patents above (power-top/ground-bottom, current-flow ordering). |

**Proposed analog-schematic metric suite** (our synthesis; cite Purchase 2002, Hsu & Lin 2022, EEschematic, and Welch & Kobourov for components):

1. **Correctness (hard)**
   - Exact isomorphism to the netlist (Section 5).
   - Drawing-ERC: zero symbol overlaps, zero wire-through-symbol, no unintended pin contact, no 4-way junctions, a junction dot at every T.
2. **Generic aesthetics**
   - Crossings, bends, total wirelength, edge-length CV, bounding-box area and aspect ratio, grid-alignment ratio.
3. **Analog conventions**
   - (a) **Rail compliance**: VDD-connected device terminals face up and the device sits in the top row; GND symmetric at the bottom.
   - (b) **PMOS-above-NMOS rate** over PMOS–NMOS pairs on a shared current path.
   - (c) **Signal-flow rate**: fraction of driver→load signal edges with Δx ≥ 0; inputs on the left boundary, outputs on the right.
   - (d) **Symmetry score** for each detected symmetric pair: |x_a + x_b − 2·axis| + |y_a − y_b| plus orientation mirrored (flipH) and mirrored routing.
   - (e) **Block compliance**: devices of a recognized block are contiguous and aligned (after Hsu & Lin).
4. **Perceptual**
   - Pairwise VLM preference plus a small expert study (task time and errors, after Purchase).
   - Optional MSSIM vs human reference (Schemato) where one exists.
   - Task-based: VLM QA accuracy on our drawings vs baselines. Didimo et al. 2025 show that readable layouts improve MLLM graph-task accuracy (Section 3).

---

## 3. LLM/VLM generation of diagrams and vector graphics; visual feedback; LLM+solver

### 3.1 Graphics-program generation

| Reference | Venue/year | URL / code | Notes |
|---|---|---|---|
| J. Belouadi, A. Lauscher, S. Eger, **AutomaTikZ: Text-Guided Synthesis of Scientific Vector Graphics with TikZ** | ICLR 2024 [V] | https://arxiv.org/abs/2310.00367 ; https://github.com/potamides/AutomaTikZ (Apache-2.0) [V] | DaTikZ (120k), CLiMA. Fine-tuned LLaMA beat GPT-4/Claude 2 on similarity. |
| J. Belouadi, S. P. Ponzetto, S. Eger (author list from memory, UNVERIFIED), **DeTikZify: Synthesizing Graphics Programs for Scientific Figures and Sketches with TikZ** | NeurIPS 2024 [V] | https://github.com/potamides/DeTikZify (Apache-2.0) [V] | DaTikZv2 (360k), SketchFig, SciCap++. **MCTS-based inference refines outputs using compile and visual-similarity feedback** without retraining. A precedent for render-in-the-loop search. |
| J. Belouadi et al., **TikZero: Zero-Shot Text-Guided Graphics Program Synthesis** | ICCV 2025 [V] | https://openaccess.thecvf.com/content/ICCV2025/html/Belouadi_TikZero_Zero-Shot_Text-Guided_Graphics_Program_Synthesis_ICCV_2025_paper.html | Image representations bridge text and programs. |
| J. A. Rodriguez et al., **StarVector: Generating Scalable Vector Graphics Code from Images and Text** | CVPR 2025, pp. 16175–16186 [V] | https://github.com/joanrod/star-vector (Apache-2.0) [V] | SVG-Stack 2M. Includes technical diagrams. |
| B. Zou, M. Cai, J. Zhang, Y. J. Lee, **VGBench** | EMNLP 2024 [V] | https://aclanthology.org/2024.emnlp-main.213 | LLMs are much weaker on **low-level** vector formats (SVG coordinates) than on high-level ones (TikZ, Graphviz). **Supports emitting a high-level plan, not coordinates.** |
| A. Zala et al., **DiagrammerGPT: Generating Open-Domain, Open-Platform Diagrams via LLM Planning** | COLM 2024 [V] | https://github.com/aszala/DiagrammerGPT (MIT) [V] | LLM "diagram plan" (entities, relations, bounding boxes) with a **planner–auditor feedback loop**. Also targets vector platforms. |
| J. Yu, D. Jiang, **GenAI-DrawIO-Creator** | arXiv 2601.05162, Jan 2026 [V] | — | Claude 3.7 → draw.io XML, prompt engineering plus XML error-checking. Weak evaluation. Cite as "LLM→draw.io exists". |
| X. Su et al., **VCG-Bench: Visual-Centric Benchmark for Structured Generation and Editing** | ICML 2026 [V] | https://arxiv.org/abs/2605.15677 | **mxGraph XML as Diagram-as-Code**. 1,449 diagrams. Metrics include mxGraph Execution Success Rate and Style Consistency Score. SOTA VLMs struggle with structural fidelity. |
| **MermaidSeqBench** | NeurIPS 2025 (workshop/track UNVERIFIED) [V-meta] | https://arxiv.org/abs/2511.14967 | LLM-as-judge for Mermaid diagram generation. |
| Draw.io official AI-generation docs and **drawio-mcp** | jgraph, 2026 [V] | https://www.drawio.com/docs/reference/diagram-generation/ ; https://github.com/jgraph/drawio-mcp (Apache-2.0) | Official XML rules, an XSD, a `search_shapes` tool, and **`postLayout:"elk"` / `routing:"libavoid"` passes** (Section 4). |

### 3.2 Visual feedback loops and VLM-as-judge

| Reference | Venue/year | URL | Notes |
|---|---|---|---|
| Z. Yang et al., **MatPlotAgent: Method and Evaluation for LLM-Based Agentic Scientific Data Visualization** | Findings of ACL 2024 [V] | https://arxiv.org/abs/2402.11453 ; https://github.com/thunlp/MatPlotAgent | Code-gen + **visual feedback agent** (GPT-4V). Removing visual feedback significantly hurts. GPT-4V scoring correlates with humans. |
| **VisJudge-Bench: Aesthetics and Quality Assessment of Visualizations** | ICLR 2026 [V] | https://arxiv.org/abs/2510.22373 ; https://github.com/HKUSTDial/VisJudgeBench | 3,090 expert-annotated samples. **GPT-5: MAE 0.553, correlation 0.428 with experts**. A fine-tuned VisJudge reaches 0.687. Use as a caveat: calibrate VLM judges and prefer pairwise judgments. |
| P. Rahmanzadehgervi et al., **Vision Language Models Are Blind** | ACCV 2024 [V] | https://arxiv.org/abs/2407.06581 | VLMs reach only about 58% on line-intersection, overlap, and counting tasks. **Do not ask the VLM to count crossings or check connectivity. Compute these in code.** |
| J. Wang et al., **Is A Picture Worth A Thousand Words? Delving Into Spatial Reasoning for VLMs (SpatialEval)** | NeurIPS 2024 [V] | https://github.com/jiayuww/SpatialEval | VLMs often underperform their text-only LLMs on spatial tasks and rely on text when available. Give the VLM both the image and a textual metric report. |
| S. Di Bartolomeo, G. Severi, V. Schetinger, C. Dunne, **Ask and You Shall Receive (a Graph Drawing): Testing ChatGPT's Potential to Apply Graph Layout Algorithms** | EuroVis 2023 short [V-meta] | https://diglib.eg.org/handle/10.2312/evs20231047 | ChatGPT asked to execute Sugiyama steps. Evidence that LLMs do not reliably run layout algorithms (detailed findings UNVERIFIED: full text returned 403). |
| W. Didimo, F. Montecchiani, T. Piselli, **Graph Drawing for LLMs: An Empirical Evaluation** | arXiv 2505.03678, 2025 [V] | https://arxiv.org/abs/2505.03678 | GPT-4o and Claude-3.7 on graph tasks from drawings. **Layout paradigm (orthogonal via OGDF vs force-directed) and human-readability improve MLLM accuracy.** Supports a "VLM-readability" metric. |

### 3.3 LLM + solver hybrid layout (general and EDA)

| Reference | Venue/year | URL | Pattern |
|---|---|---|---|
| W. Feng et al., **LayoutGPT** | NeurIPS 2023 [V] | https://github.com/UCSB-AI/LayoutGPT (MIT) [V] | LLM emits CSS-like layouts with in-context exemplars. Structured format improves numeric and spatial faithfulness. |
| Y. Yang et al., **Holodeck** | CVPR 2024 [V] | https://arxiv.org/abs/2312.09067 | **GPT-4 outputs spatial relational constraints, then a solver optimizes the layout.** The cleanest analogue of our design. |
| F.-Y. Sun et al., **LayoutVLM: Differentiable Optimization of 3D Layout via VLMs** | CVPR 2025 [V] | https://ai.stanford.edu/~sunfanyun/layoutvlm/ | VLM produces numeric init plus relational constraints, solved by differentiable optimization. Self-consistent decoding. |
| R. Aguina-Kang et al., **Open-Universe Indoor Scene Generation using LLM Program Synthesis and Uncurated Object Databases** | arXiv 2403.09675, 2024 [V] | https://arxiv.org/abs/2403.09675 | LLM writes a declarative layout program, compiled to constraints and solved by gradient-based optimization. |
| B. Liu et al., **LayoutCopilot: LLM-powered multi-agent framework for interactive analog layout** | arXiv 2406.18873 (v3 Jan 2025) [V] | https://arxiv.org/abs/2406.18873 | Natural language → layout-tool commands and constraints (analog). |
| G. Chen, K. Zhu, …, B. Yu, D. Z. Pan, **LLANA: LLM-Enhanced Bayesian Optimization for Analog Layout Constraint Generation** | arXiv 2406.05250, 2024 [V] | https://arxiv.org/abs/2406.05250 | LLM proposes analog layout constraints, then BO. |
| I. Uchendu et al., **See it to Place it: Evolving Macro Placements with VLMs (VeoPlace)** | arXiv 2603.28733, Mar 2026 [V] | https://arxiv.org/abs/2603.28733 | A **VLM constrains a base placer to sub-regions**, with evolutionary refinement. Better than learning-based placers on 9/10 benchmarks. |
| S.-C. Lu et al., **Subitizing-Inspired LLMs for Floorplanning** | arXiv 2504.12076, 2025 [V] | https://arxiv.org/abs/2504.12076 | Fine-tuned LLM produces floorplans directly. Only small module counts work: a "small-n" regime. |

**Design implication (for the method section).** The LLM outputs a JSON plan with discrete decisions:
- block roles
- row index per device (VDD / PMOS-load / PMOS-cascode / … / NMOS-tail / GND)
- left-to-right order within rows
- symmetric pairs and axis
- orientation flags (flipH)
- which nets get rail symbols and which get wires
- port sides

A CP-SAT or MILP model (e.g., OR-Tools) then solves integer grid coordinates with these constraints:
- row equality
- symmetry: x_a + x_b = 2·X_axis, y_a = y_b
- ordering: x_a + w_a + gap ≤ x_b
- vertical alignment of stacked cascodes: x_a = x_b
- non-overlap

The objective is weighted wirelength plus estimated crossings. The router follows. VLM critique only proposes *edits to the plan*, which are accepted only if (i) isomorphism holds and (ii) the computed metrics do not regress. This is Holodeck/LayoutVLM-style, applied to EDA.

---

## 4. Tooling facts (concrete)

### 4.1 draw.io / diagrams.net file format [V]

Sources:
- https://www.drawio.com/docs/reference/diagram-generation/
- https://cdn.jsdelivr.net/npm/@drawio/mcp@1.5.0/src/xml-reference.md
- https://www.drawio.com/docs/reference/diagram-generation/style-reference/

**Skeleton.** A bare `<mxGraphModel>` is also accepted; draw.io wraps it in `<mxfile>`/`<diagram>` automatically.

```xml
<mxfile host="netlist2schematic">
  <diagram id="page-1" name="OTA">
    <mxGraphModel grid="1" gridSize="10" guides="1" connect="1" arrows="1" page="0" math="0" shadow="0">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        ...cells with parent="1"...
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

**Rules and cell anatomy**
- `id="0"` is the root and `id="1" parent="0"` is the default layer. Both are required.
- **No XML comments.** Use unique ids, escape `< > & "`, and generate uncompressed XML.
- **Vertex:** `<mxCell id=".." value="label" style="k=v;k=v;" vertex="1" parent="1"><mxGeometry x y width height as="geometry"/></mxCell>`. Coordinates start at the top-left, with y pointing down.
- **Edge:** `<mxCell id=".." edge="1" source="vertexId" target="vertexId" parent="1" style="..."><mxGeometry relative="1" as="geometry"/></mxCell>`. The `mxGeometry relative="1"` child is mandatory.

**Waypoints**

```xml
<mxGeometry relative="1" as="geometry"><Array as="points"><mxPoint x="250" y="200"/><mxPoint x="350" y="200"/></Array></mxGeometry>
```

**Attaching an edge to a specific pin**
- Use edge-style keys `exitX, exitY` (on the source) and `entryX, entryY` (on the target), each in [0,1] relative to the shape bounds.
- Add `exitPerimeter=0;entryPerimeter=0;` so the point is used as-is rather than projected onto the perimeter (default 1).
- `exitDx/exitDy/entryDx/entryDy` are absolute offsets.
- The pin coordinates to use are the stencil's `<constraint x y>` points (Section 4.2). Example: an edge from NMOS M1's drain is `exitX=1;exitY=0;exitPerimeter=0;`.

**Vertex connection points via style** [V, seen in the draw.io sidebar source]: `points=[[0.5,0,0],[1,0.5,0],[0.5,1,0],[0,0.5,0]]` gives `[x, y, perimeterFlag]` per point (used by the JS-defined `signal_sources.source`).

**Other useful styles**
- `edgeStyle=orthogonalEdgeStyle` (also `elbowEdgeStyle`, `segmentEdgeStyle`, none)
- `rounded=0`
- `endArrow=none;startArrow=none` for wires
- `jumpStyle=arc|gap|sharp` with `jumpSize=6` for crossing hops. Note: Horowitz & Hill style uses a plain crossing with no dot; hops are optional.
- `flipH=1`, `flipV=1`, `rotation=<deg>`, `direction=north|south|east|west`, `aspect=fixed`, `connectable=0|1`
- `portConstraint=eastwest|northsouth|perimeter|fixed`

**Junction dots.** draw.io edges are 2-terminal, so represent each multi-pin net as a tree. Explicit junction vertices make re-extraction trivial and follow the dot convention: `style="ellipse;fillColor=#000000;strokeColor=none;"` with size 6×6, or `shape=waypoint` (UNVERIFIED whether `waypoint` renders a visible dot).

**Determinism.** To render exactly the route the solver computed, give the full waypoint list. With `edgeStyle=orthogonalEdgeStyle`, draw.io may insert extra segments between waypoints or pins (behavior UNVERIFIED; test it). Using no `edgeStyle` with a complete orthogonal polyline avoids re-routing.

**Compression.** Saved files may contain a deflated `<diagram>` payload: URL-encode → raw deflate → Base64. Decode with `zlib.decompress(base64.b64decode(txt), -15)` and then `urllib.parse.unquote`.

**Validation**
- XSD: https://github.com/jgraph/drawio-mcp/blob/main/shared/mxfile.xsd
- Style reference: https://github.com/jgraph/drawio-mcp/blob/main/shared/style-reference.md
- Both are linked from the official docs [V].

### 4.2 Electrical shape library: exact style strings and pin coordinates [V]

Extracted from:
- `src/main/webapp/js/diagramly/sidebar/Sidebar-Electrical.js`, palettes "Electrical / Transistors", "/ Resistors", "/ Capacitors", "/ Inductors", "/ Diodes", "/ Sources", "/ Misc", …
- the stencil XMLs `src/main/webapp/stencils/electrical/{transistors,mosfets1,resistors,capacitors,inductors,signal_sources,abstract,diodes,miscellaneous}.xml` in https://github.com/jgraph/drawio (dev branch, fetched 2026-10-02)

Pin coordinates below are the stencil `<constraint>` points, relative to the shape's bounding box (x right, y down).

**Common prefix** (the `s` variable in the sidebar; types such as resistors, capacitors, and sources also prepend `pointerEvents=1;`):

```
verticalLabelPosition=bottom;shadow=0;dashed=0;align=center;html=1;verticalAlign=top;shape=
```

| Device | Full style string (as created by the sidebar) | Sidebar default W×H | Stencil native W×H | Pins (name=(x,y)) and terminal mapping |
|---|---|---|---|---|
| NMOS (3-terminal, textbook) | `verticalLabelPosition=bottom;shadow=0;dashed=0;align=center;html=1;verticalAlign=top;shape=mxgraph.electrical.transistors.nmos;pointerEvents=1;` | 60×100 | 70×110, aspect=fixed | `NE=(1,0)` = **Drain**, `SE=(1,1)` = **Source** (arrow on bottom lead pointing out), `W=(0,0.5)` = **Gate** |
| NMOS with bulk | `…shape=mxgraph.electrical.transistors.nmos_bulk;pointerEvents=1;` | 60×100 | 70×110 | D `NE=(1,0)`, B `E=(1,0.5)`, S `SE=(1,1)`, G `W=(0,0.5)` |
| PMOS (3-terminal) | `…shape=mxgraph.electrical.transistors.pmos;pointerEvents=1;` | 60×100 | 70×110 | `NE=(1,0)` = **Source** (arrow on top lead pointing in), `SE=(1,1)` = **Drain**, `W=(0,0.5)` = Gate |
| PMOS with bulk | `…shape=mxgraph.electrical.transistors.pmos_bulk;pointerEvents=1;` | 60×100 | 70×110 | S `NE`, B `E=(1,0.5)`, D `SE`, G `W` |
| MOSFET, IC style (named pins) | `…shape=mxgraph.electrical.mosfets1.mosfet_ic_n;` / `mosfet_ic_p;` | 95×100 | 100×110 | `G=(0,0.7182)`, `D=(0.7,0)`, `S=(0.7,1)` |
| MOSFET, no bulk (named pins) | `…shape=mxgraph.electrical.mosfets1.mosfet_n_no_bulk;` / `mosfet_p_no_bulk;` | 95×100 | 100×110 | `G=(0,0.5)`, `D=(0.7,0)`, `S=(0.7,1)` |
| Discrete-style MOSFET | `…shape=mxgraph.electrical.mosfets1.n-channel_mosfet_1;` / `p-channel_mosfet_1;` | 95×100 | 100×110 | `G=(0,0.7182)`, `D=(0.7,0)`, `S=(0.7,1)` |
| BJT NPN / PNP | `…shape=mxgraph.electrical.transistors.npn_transistor_1;` / `pnp_transistor_1;` | 95×100 | 100×110 | `NE=(0.7,0)`, `SE=(0.7,1)`, `W=(0,0.5)` (B) |
| BJT NPN / PNP, compact | `…transistors.npn_transistor_5;` / `pnp_transistor_5;` | 64×100 | 70×110 | `NE=(1,0)`, `SE=(1,1)`, `W=(0,0.5)` |
| Resistor, IEC box | `pointerEvents=1;verticalLabelPosition=bottom;shadow=0;dashed=0;align=center;html=1;verticalAlign=top;shape=mxgraph.electrical.resistors.resistor_1;` | 100×20 | 100×20 | `in=(0,0.5)`, `out=(1,0.5)` |
| **Resistor, US zig-zag** | `pointerEvents=1;…;shape=mxgraph.electrical.resistors.resistor_2;` | 100×20 | 100×20 | `in=(0,0.5)`, `out=(1,0.5)` |
| Capacitor (two straight plates) | `pointerEvents=1;…;shape=mxgraph.electrical.capacitors.capacitor_1;` | 100×60 | 100×60 | `in=(0,0.5)`, `out=(1,0.5)` |
| Capacitor (curved plate) / electrolytic (+) | `…capacitors.capacitor_2;` / `…capacitors.capacitor_3;` | 100×60 | 100×60 | `in=(0,0.5)`, `out=(1,0.5)` |
| Inductor | `pointerEvents=1;…;shape=mxgraph.electrical.inductors.inductor_3;` (100×8) / `inductor_5;` (100×14) / `inductor_1;` (100×15) | see left | inductor_1 60×15 | inductor_1/3: `in=(0,1)`, `out=(1,1)`; inductor_5: `in=(0,0.6446)`, `out=(1,0.6446)` |
| Diode | `pointerEvents=1;fillColor=strokeColor;…;shape=mxgraph.electrical.diodes.diode;` | 100×60 | 100×60 | `in=(0,0.5)` (anode), `out=(1,0.5)` (cathode); polarity UNVERIFIED, check the glyph |
| Independent source (JS shape) | `pointerEvents=1;…;shape=mxgraph.electrical.signal_sources.source;aspect=fixed;points=[[0.5,0,0],[1,0.5,0],[0.5,1,0],[0,0.5,0]];elSignalType=ac;` (variants: `dc1`, `dc2`, `dc3`, `square`, `triangular`, `sawtooth`, `pulse`, `noise`, `ideal`, …) | 60×60 | (JS) | N=(0.5,0), E, S=(0.5,1), W via `points`. Exact glyph of `dc1/dc2/dc3` is UNVERIFIED: preview it. |
| Dependent source (diamond) | same + `elSourceType=dependent;` (e.g., `elSignalType=dc2;elSourceType=dependent;`) | 60×60 | (JS) | as above |
| Current source | `pointerEvents=1;…;shape=mxgraph.electrical.signal_sources.current_source;` | 40×60 | 40×60 | `N=(0.5,0)`, `S=(0.5,1)` (arrow direction: preview) |
| DC source, battery-like | `…signal_sources.dc_source_1;` | 70×75 | 70×75 | `N=(0.58,0.135)`, `S=(0.58,0.935)` |
| **Ground** | `pointerEvents=1;…;shape=mxgraph.electrical.signal_sources.signal_ground;` | 45×30 | 90×60 | `N=(0.5,0)` |
| Protective earth | `…signal_sources.protective_earth;` | 25×20 | 50×40 | `N=(0.5,0)` |
| **VDD** (as in sidebar) | `verticalLabelPosition=top;verticalAlign=bottom;shape=mxgraph.electrical.signal_sources.vdd;shadow=0;dashed=0;align=center;strokeWidth=1;fontSize=24;html=1;flipV=1;` with value `V<sub>dd</sub>` | 60×40 | 60×40 | stencil `N=(0.5,0)`; with `flipV=1` the pin renders at bottom-center (flip handling by draw.io assumed; verify) |
| **VSS** | `pointerEvents=1;…;shape=mxgraph.electrical.signal_sources.vss2;fontSize=24;flipV=1;` with value `V<sub>ss</sub>` | 60×40 | 60×40 | stencil `S=(0.5,1)`; renders at top-center with flipV |
| Op-amp | `verticalLabelPosition=bottom;…;shape=mxgraph.electrical.abstract.operational_amp_1;` | 98×90 | 98×90 | `in-=(0,0.1667)`, `in+=(0,0.8333)`, `out=(1,0.5)`, `control1=(0.612,0.11)`, `control2=(0.612,0.89)` (supplies). `operational_amp_2` adds `out+=(0.815,0.292)`, `out-=(0.815,0.708)` (fully differential). Also in the stencil set: `ota_1/2/3`, `amplifier`. |
| Wire terminal / port dot | `verticalLabelPosition=bottom;shadow=0;dashed=0;align=center;html=1;verticalAlign=top;strokeWidth=1;shape=ellipse;perimeter=ellipsePerimeter;` | 15×15 | n/a | perimeter |

**Practical notes**
- **Use the stencil's native aspect ratio** (transistors 70×110, or a uniform scale such as 56×88) so that `x + cx·W, y + cy·H` coincides exactly with the drawn lead end. The sidebar default of 60×100 differs from 70:110 under `aspect=fixed`. Whether draw.io compensates for that in connection points is UNVERIFIED.
- **Pin-table lookup in your code.** `{('transistors.nmos','D'):(1,0), ('transistors.nmos','S'):(1,1), ('transistors.nmos','G'):(0,0.5), ('transistors.pmos','S'):(1,0), ('transistors.pmos','D'):(1,1), …}`.
- **Orientation.**
  - For a mirrored left half of a differential pair, use `flipH=1`; the gate then sits on the right. Compute absolute pin positions as x' = 1 − x.
  - For vertical R/C/L (loads, Miller cap), use `rotation=90` (geometry stays 100×20; rotate pins about the center) or `direction=south`. Both are standard style keys [V]; the pin-transform semantics are UNVERIFIED for `direction`, so build a 1-minute calibration test (generate each shape and orientation, export SVG, compare lead ends to your computed pins).
- **Bulk terminals.** Analog textbook style usually omits the 4th terminal when B=S, or for NMOS B=GND / PMOS B=VDD. Use `nmos_bulk/pmos_bulk` only when bulk is non-trivial.

### 4.3 Minimal draw.io example: NMOS common-source stage with a resistor load

```xml
<mxGraphModel grid="1" gridSize="10" page="0">
  <root>
    <mxCell id="0"/>
    <mxCell id="1" parent="0"/>
    <mxCell id="VDD" value="V&lt;sub&gt;dd&lt;/sub&gt;" style="verticalLabelPosition=top;verticalAlign=bottom;shape=mxgraph.electrical.signal_sources.vdd;shadow=0;dashed=0;align=center;strokeWidth=1;fontSize=14;html=1;flipV=1;" vertex="1" parent="1">
      <mxGeometry x="245" y="20" width="60" height="40" as="geometry"/>
    </mxCell>
    <mxCell id="RD" value="R&lt;sub&gt;D&lt;/sub&gt;" style="pointerEvents=1;verticalLabelPosition=bottom;shadow=0;dashed=0;align=center;html=1;verticalAlign=top;shape=mxgraph.electrical.resistors.resistor_2;rotation=90;" vertex="1" parent="1">
      <mxGeometry x="225" y="110" width="100" height="20" as="geometry"/>
    </mxCell>
    <mxCell id="M1" value="M1" style="verticalLabelPosition=bottom;shadow=0;dashed=0;align=center;html=1;verticalAlign=top;shape=mxgraph.electrical.transistors.nmos;pointerEvents=1;" vertex="1" parent="1">
      <mxGeometry x="205" y="180" width="70" height="110" as="geometry"/>
    </mxCell>
    <mxCell id="GND" style="pointerEvents=1;verticalLabelPosition=bottom;shadow=0;dashed=0;align=center;html=1;verticalAlign=top;shape=mxgraph.electrical.signal_sources.signal_ground;" vertex="1" parent="1">
      <mxGeometry x="252" y="330" width="45" height="30" as="geometry"/>
    </mxCell>
    <mxCell id="w1" style="endArrow=none;html=1;rounded=0;exitX=0.5;exitY=0;exitPerimeter=0;entryX=0;entryY=0.5;entryPerimeter=0;" edge="1" parent="1" source="VDD" target="RD">
      <mxGeometry relative="1" as="geometry"/>
    </mxCell>
    <mxCell id="w2" style="endArrow=none;html=1;rounded=0;exitX=1;exitY=0.5;exitPerimeter=0;entryX=1;entryY=0;entryPerimeter=0;" edge="1" parent="1" source="RD" target="M1">
      <mxGeometry relative="1" as="geometry"/>
    </mxCell>
    <mxCell id="w3" style="endArrow=none;html=1;rounded=0;exitX=1;exitY=1;exitPerimeter=0;entryX=0.5;entryY=0;entryPerimeter=0;" edge="1" parent="1" source="M1" target="GND">
      <mxGeometry relative="1" as="geometry"/>
    </mxCell>
  </root>
</mxGraphModel>
```

This is illustrative only. Coordinates were not render-checked, and with `rotation=90` the resistor's "in" pin lands at the top after rotation (verify in the calibration test).

### 4.4 Headless export: draw.io XML → PNG/SVG/PDF on Linux

**drawio-desktop CLI options** [V, verbatim from `jgraph/drawio-desktop/src/main/args.js`, fetched 2026-10-02]:
- **Export and output:** `-x/--export`, `-r/--recursive`, `--timeout <seconds>`, `-o/--output <file|folder>`, `-f/--format <pdf|png|jpg|svg|xml|html>` (valid formats regex `^(pdf|svg|png|jpeg|jpg|xml|html)$`), `-q/--quality`
- **Appearance:** `-t/--transparent`, `-e/--embed-diagram` ("includes a copy of the diagram (for PNG, SVG and PDF formats only)", which makes the exported PNG re-editable), `--embed-svg-images`, `--embed-svg-fonts <true/false>`, `-b/--border <px>`, `-s/--scale`, `--width`, `--height`, `--crop` (PDF), `--size` (`diagram` crops)
- **Pages and layers:** `-a/--all-pages`, `-p/--page-index` (1-based), `-l/--layers`, `-g/--page-range`, `-u/--uncompressed`
- **Theme:** `--theme dark|light|auto` (`--svg-theme` deprecated)
- **Model operations:** `--layout <name|json>` ("run a layout on the diagram after opening it"), `--normalize` ("repair the model before anything else touches it")
- **Updates:** `--disable-update`

**Recipes**

```bash
# Native (Debian/Ubuntu): install the .deb from https://github.com/jgraph/drawio-desktop/releases
xvfb-run -a drawio --no-sandbox -x -f png -s 2 -b 10 -o out.png  in.drawio
xvfb-run -a drawio --no-sandbox -x -f svg --embed-svg-images -o out.svg in.drawio
xvfb-run -a drawio --no-sandbox -x -f pdf --crop -o out.pdf in.drawio
xvfb-run -a drawio --no-sandbox -x -f png -e -o out.drawio.png in.drawio   # PNG with embedded editable XML
# Batch a folder:
xvfb-run -a drawio --no-sandbox -x -r -f svg -o out_dir/ in_dir/

# Docker (no local Electron/xvfb setup; entrypoint wraps xvfb):
docker run --rm -w /data -v "$PWD":/data rlespinasse/drawio-desktop-headless -x -f png -s 2 -o out.png in.drawio
#   tags: :latest (incl. CJK fonts) / :minimal ; env DRAWIO_DESKTOP_COMMAND_TIMEOUT (default 10s)
#   non-root: add  -u $(id -u):$(id -g) -e HOME=/data/home -v /etc/passwd:/etc/passwd
docker run --rm -v "$PWD":/data rlespinasse/drawio-export --format png   # folder-level wrapper (+adoc/md modes)
```

Sources [V]:
- https://github.com/rlespinasse/docker-drawio-desktop-headless (MIT, active 2026-09)
- https://github.com/rlespinasse/drawio-export (MIT)
- https://linuxcommandlibrary.com/man/drawio (shows `xvfb-run -a drawio --no-sandbox --export --format png diagram.drawio`)

Electron needs a display, hence `xvfb-run`. `--no-sandbox` is required when running as root in containers. libGL and dbus warnings are harmless (per community docs). The Windows equivalent is `draw.io.exe -x -f png -o out.png in.drawio`; the install path is UNVERIFIED.

**Alternatives**
- **Headless Chrome + draw.io JS.** Load `https://viewer.diagrams.net/js/viewer-static.min.js` and render `<div class="mxgraph" data-mxgraph='{"xml":...}'>` [V, official docs], then screenshot or print-to-PDF via Puppeteer/Playwright. This is essentially the approach in "Truly headless draw.io exports" (fasterthanli.me; it loads `mxClient.js` in headless Chrome, no Xvfb) [V].
- `jgraph/draw-image-export2`: Node + Puppeteer export server, **archived** [V].
- `jgraph/export-server`: **end of life**, per https://github.com/jgraph/docker-drawio [V].
- **drawio-mcp** (`npx @drawio/mcp`, Apache-2.0) [V]:
  - tools `create_diagram` and `search_shapes` (10k+ shapes; returns style strings)
  - layout passes **`postLayout:"elk"`** (layered re-layout) and **`routing:"libavoid"`** (keep positions, reroute orthogonally around shapes)
  - optional export through the local drawio-desktop CLI
  - This makes a cheap "draw.io-native ELK/libavoid" baseline.

### 4.5 Alternative render backends and baselines

| Backend | Facts | URL |
|---|---|---|
| **schemdraw** (Python) | v0.23 (2026-05-29), MIT. Matplotlib and SVG backends. Elements `NFet`, `PFet`, `NFet4`, `PFet4`, `JFet*`, BJTs, op-amps. Anchors are accessible as `elm.gate/.drain/.source` [V]. Imperative "drawing cursor" placement makes it easy to render solver coordinates. Not editable as a schematic. | https://schemdraw.readthedocs.io ; https://github.com/cdelker/schemdraw |
| **CircuiTikZ** (LaTeX) | v1.8.7 (2026-09-12), LPPL/GPL [V]. `nmos`, `pmos` (and `nfet`/`pfet`, `nmosd`, …) tripoles with anchors `G`, `D`, `S` (bulk anchors on bulk variants) [V-meta from changelog snippets]. Publication-quality output; Schemato v1 targeted it. | https://ctan.org/pkg/circuitikz |
| **KiCad** (`.kicad_sch`) | **kicad-skip** (LGPL-2.1; KiCad 7+ s-expressions): can `new()` wires, labels, global labels, and text, but only **clone** existing symbols [V]. **SKiDL** (MIT): netlist-as-Python, "Create SVG schematics, editable KiCad schematic files (KiCad 6–10), or DOT graphs" [V]. Also `kicad-sch-api` (forum post, UNVERIFIED maturity). | https://github.com/psychogenic/kicad-skip ; https://github.com/devbisme/skidl |
| **LTspice `.asc`** | Line-oriented text [V, KiCad importer docs]: `Version 4`, `SHEET n w h`, `WIRE x1 y1 x2 y2`, `FLAG x y name` (name `0` = ground), `IOPIN x y In/Out/BiDir`, `SYMBOL name x y R0/R90/R180/R270/M0/M90/M180/M270`, `WINDOW n x y just size`, `SYMATTR InstName/Value/SpiceLine`, `TEXT … !directive`. Symbol `.asy` files: `PIN x y just off` + `PINATTR PinName/SpiceOrder`. 16 LTspice units = 50 mil grid. **Emitting `.asc` as a second backend gives head-to-head comparison with Weave and Schemato.** | https://dev-docs.kicad.org/en/import-formats/ltspice/index.html |
| **Xschem** | GPL schematic editor for IC/open PDKs (sky130 symbols), text `.sch` and `.sym`, SPICE netlisting. A Python lib (`pyxschem`) exists (UNVERIFIED maturity). An IC-designer-native alternative backend. | https://xschem.sourceforge.io/stefan/xschem_man/xschem_man.html |
| **netlistsvg** | See 2.1. Needs a custom MOSFET skin. | https://github.com/nturley/netlistsvg |

### 4.6 Re-extracting connectivity from the generated draw.io (verification stage)

1. **Load** the file. If `<diagram>` holds text instead of `<mxGraphModel>`, decompress it (raw inflate of the Base64 payload, then URL-unquote).
2. **Classify cells.** Vertices whose style has `shape=mxgraph.electrical.*` are devices or rails; junction vertices (e.g., tag `junction=1` in style, or a custom attribute via `<object>` wrapper) are net nodes. Edges have `source` and `target` attributes.
3. **Resolve terminals.** For each edge end, parse `exitX/exitY` (or `entryX/entryY`), apply the inverse flip and rotation, and snap to the nearest pin in the pin table (tolerance 0.05). If the constraint is missing, flag it as an "unpinned connection" error: draw.io would float it on the perimeter.
4. **Build nets.** Union-find over (device, pin) and junction ids. Rail symbols (`vdd`, `signal_ground`, `vss2`) and named labels merge into global nets by their `value`.
5. **Geometric drawing-ERC**, using rendered coordinates computed from geometry plus waypoints, or parsed from exported SVG:
   - every polyline endpoint coincides with its pin
   - no segment passes through another pin or symbol bbox
   - any T-contact has a junction dot
   - no 4-way junctions
   - no collinear overlapping segments of different nets
6. **Compare** the result to the input netlist via Section 5.

---

## 5. Graph matching for evaluation

### 5.1 References

| Reference | Venue/year | URL | Notes |
|---|---|---|---|
| C. Ebeling, **GeminiII: A Second Generation Layout Validation Program** | ICCAD 1988, pp. 322–325 [V-meta] | https://www.ece.iit.edu/~eoruklu/courses/ece429/tutorial/gemini.html | LVS as graph isomorphism on device–net graphs (iterative partition refinement). |
| SubGemini (Ohlrich, Ebeling et al.) | DAC 1993 [V-meta] | see R10 | Subcircuit recognition = subgraph isomorphism. |
| netgen LVS: `permute transistors` | Open Circuit Design tooling [V-meta, via sky130/forum usage] | https://vlsiarch.ecen.okstate.edu/VLSI/netgen.htm | Declares MOSFET source/drain permutable before `lvs`. The standard precedent for S/D symmetry. |
| NetworkX VF2 / VF2++ | docs [V] | https://networkx.org/documentation/stable/reference/algorithms/isomorphism.vf2.html ; https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.isomorphism.vf2pp.vf2pp_is_isomorphic.html | `GraphMatcher(G1,G2,node_match,edge_match)` supports `is_isomorphic`, `subgraph_is_isomorphic` (node-induced), `subgraph_is_monomorphic`, and `subgraph_isomorphisms_iter`. **`vf2pp_is_isomorphic(G1,G2,node_label=…)` supports node labels only** (no edge labels). |
| NetworkX GED | docs [V] | https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.similarity.graph_edit_distance.html | `graph_edit_distance(G1,G2,node_match,edge_match,…,upper_bound,timeout)`; default cost 1 for insertion and deletion, 0 for substitution; `optimize_graph_edit_distance` for anytime approximation. |
| **Masala-CHAI GED normalization** | arXiv 2411.14299 [V] | — | S = (1 − GED(G1,G2)/GED_max) × 100%. "GED_max, obtained by summing the number of nodes and edges in both graphs". Graph = **components as nodes (typed: R, C, MOSFET…), edges = interconnections**, label-invariant; MOSFET terminal handling not specified. |
| **Schemato GED** | MLCAD 2025 [V] | — | NetworkX GED normalized as 1 − GED/(max nodes + max edges). Weave reports Schemato's average as 0.35 and GPT-4o's as 0.23 [V]. |
| Weave verifier | arXiv 2607.03835 [V] | — | Exact net-partition comparison (MATCH/MISMATCH), with a mutation sanity test: deleting a wire or renaming a net gives MISMATCH [V]. |

### 5.2 Recommended representation (handles MOSFET S/D symmetry)

Use a **pin-gadget bipartite graph**:
- a device node labeled with the device type (optionally with W/L)
- one pin node per terminal, labeled `type.role`, where for symmetric MOSFETs **both D and S get role `sd`**
- net nodes labeled `net`, except that global and port nets get unique labels (`net:VDD`, `net:GND`, `net:port:VIN+` …) so the mapping is anchored

This works with `vf2pp` (node labels only). It handles D=S shorts without multigraphs, and a swapped D/S then counts as equivalent, as in netgen's `permute transistors`. For asymmetric devices (LDMOS, diodes, polarized caps, sources) keep distinct roles.

```python
import networkx as nx
SYM = {"nmos", "pmos"}                      # source/drain permutable
GLOBAL = {"0": "GND", "gnd": "GND", "vss": "GND", "vdd": "VDD"}

def pin_graph(devices, ports=()):
    """devices: iterable of (name, dtype, {pin: net}); pins in {'d','g','s','b',...}"""
    G = nx.Graph()
    for name, dtype, pins in devices:
        dn = ("dev", name); G.add_node(dn, label=dtype)
        for pin, net in pins.items():
            role = "sd" if (dtype in SYM and pin in ("d", "s")) else pin
            pn = ("pin", name, pin); G.add_node(pn, label=f"{dtype}.{role}")
            net = GLOBAL.get(net.lower(), net)
            nn = ("net", net)
            G.add_node(nn, label=(f"net:{net}" if net in ("VDD", "GND") or net in ports else "net"))
            G.add_edge(dn, pn); G.add_edge(pn, nn)
    return G

def exact_equivalent(G_ref, G_drawn):
    # fast necessary check, then exact VF2++
    if nx.weisfeiler_lehman_graph_hash(G_ref, node_attr="label") != \
       nx.weisfeiler_lehman_graph_hash(G_drawn, node_attr="label"):
        return False
    return nx.vf2pp_is_isomorphic(G_ref, G_drawn, node_label="label")

def ged_similarity_pct(G1, G2, timeout=30):   # Masala-CHAI-style normalization
    ged = nx.graph_edit_distance(G1, G2, node_match=lambda a, b: a["label"] == b["label"],
                                 timeout=timeout)          # upper bound if it times out
    gmax = G1.number_of_nodes() + G1.number_of_edges() + G2.number_of_nodes() + G2.number_of_edges()
    return 100.0 * (1.0 - ged / gmax)
```

**Notes**
1. Report **exact-isomorphism pass rate** as the primary correctness metric (as Weave does). Report GED similarity only for comparability with Schemato and Masala-CHAI, and build *their* component-level graph when quoting against their numbers. A timed-out exact GED is an upper bound, so state the timeout.
2. **Subcircuit recognition** reuses the same machinery: `GraphMatcher(G_circuit, G_template, node_match=…)` with `subgraph_monomorphisms_iter()` (monomorphism, because extra connections at template boundary nets must be allowed). Mark template boundary nets as wildcard (`net`) and internal nets as requiring degree equality if exactness is needed.
3. Parallel or series device merging (LVS-style reduction) is **not** desired for drawing verification, because every netlist device must appear in the drawing. Keep devices 1:1.

---

## 6. Suggested baselines, datasets, and the positioning checklist

**Baselines**
- Weave (deterministic ELK + verify; CLI available)
- elkjs raw on the pin graph
- draw.io-native `postLayout:"elk"` and `routing:"libavoid"`
- netlistsvg with a custom MOSFET skin
- Graphviz `dot` (ortho without ports caveat)
- LLM-only draw.io XML generation (GPT/Claude/Gemini; VCG-Bench shows this is weak)
- EEschematic (MIT code, Gemini)
- Schemato (no code; use the reported numbers on Circuits-LTSpice 117)
- Hsu & Lin 2022 (no code found; reproduce the metrics definitions)

**Datasets**
- Circuits-LTSpice (117 netlisted circuits; shared by Schemato and Weave) [V]
- Masala-CHAI (7,500 textbook schematics with netlists, plus images as human references)
- AMSNet
- GANA_circuit_data
- AnalogCoder benchmark netlists
- GENIE-ASI op-amp benchmark (300 netlists from ACST)
- ALIGN examples

**Positioning checklist**
- (i) Matches Weave's 100% verified connectivity.
- (ii) Analog-convention metrics: rails, PMOS/NMOS rows, symmetry, signal flow, block compliance.
- (iii) A human or expert study plus a calibrated VLM judge (VisJudge caveat).
- (iv) Editable draw.io output.
- (v) Ablations: no recognition, no LLM plan (ELK only), no solver (LLM coordinates), no VLM loop.

---

## 7. UNVERIFIED / to-check list

- ALIGN DAC 2019 paper exact title and author list (only the arXiv 2008.10682 system paper was checked).
- Masala-CHAI final venue.
- MermaidSeqBench exact NeurIPS 2025 track.
- AMSNet author list.
- Hightower 1969 details.
- Petre 1995 content specifics (paywalled).
- Di Bartolomeo 2023 detailed findings (PDF 403).
- draw.io behavior:
  - whether connection points compensate for `aspect=fixed` when cell size ≠ stencil aspect
  - pin transforms under `direction=` and `rotation=`
  - whether `edgeStyle=orthogonalEdgeStyle` adds segments when waypoints are given
  - whether `shape=waypoint` renders a visible junction dot
  - the exact glyphs for `elSignalType=dc1/dc2/dc3`
  - current-source arrow direction
  - diode anchor polarity
- ALIGN primitive acronym semantics (port lists and constraint pragmas are verified; the expansions are interpretive).
- elkjs acceptance of short `elk.*` option keys (commonly used; not re-checked).
- Whether `org.eclipse.elk.layered.mergeEdges` helps draw multi-pin nets (UNVERIFIED suggestion).
- Windows draw.io CLI path.
- Exact apt packages needed by drawio-desktop under Xvfb.
