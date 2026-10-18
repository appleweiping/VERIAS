# Topic D survey (round 4): human-drawn ground truth and reference-based / readability metrics

Prepared 2026-10-18 for ANCHOR (DAC 2027). Scope: (1) datasets with a netlist ↔ human-drawn schematic
correspondence; (2) metrics that compare a generated drawing with a reference drawing, diagram-readability
metrics, schematic conventions, and the validity of human and VLM judges; (3) a recommended reference-based
metric suite for analog schematics when only a few references exist.

This file **adds to** three earlier documents and does not repeat them:
- `idea-stage/lit/D_method_foundations_tooling.md` §2.5: Purchase 1997/2002, Ware 2002, Dwyer 2009, Welch–Kobourov,
  Mooney 2024, GLAM, Störrle, Burroughs 1980, Petre, Horowitz & Hill, VisJudge, "VLMs are blind", Didimo 2025.
- `refine-logs/round4/survey/netlist_to_schematic.md` (Topic A) §0, §4, §6–8: who compares against human drawings
  (Schemato MSSIM/BLEU, HOLA, DeepDrawing, Diagram-MMU, SciFlow-Bench, MultModLM), image→netlist readers
  (AMSnet 2.0, Image2Net, Netlistify, SINA, PCBnet, Masala-CHAI, CGHD), and a first GT inventory.
- `refine-logs/round4/PLAN.md` §2–3 and `src/n2s/designer_fidelity.py`: ALIGN-Ref (9 designer drawings from the
  pinned ALIGN git store), the DF metric (τ-b, ARI, mirror-pair F1, port side, label F1), ceiling and content-free
  baselines.

Legend: **[V]** = primary source read in this session (paper text, arXiv abstract/HTML, repo tree or files).
**[V-meta]** = bibliographic metadata confirmed (Crossref, Semantic Scholar, arXiv API, publisher page), content
not read or only abstract-level. **UNVERIFIED** = not confirmed; do not cite as fact.

---

## 0. Executive summary (new findings first)

1. **AnalogGenie ships two human drawings per circuit, and they map 1:1 onto ANCHOR's AG-dev/AG-test netlists.**
   - `github.com/xz-group/AnalogGenie` (MIT) `Dataset/<id>/` holds `<id>.cir`, `Book<id>.png` (crop of the textbook
     or paper figure), `Cadence<id>.png` (a Virtuoso schematic screenshot of the same circuit), `Pagenumber<id>.txt`
     (source page or paper reference) and `Port<id>.txt` [V, repo tree and two downloaded folders].
   - Counts (repo tree, this session): 3,350 folders; **2,950 with a Book image, 2,949 with both Book and Cadence**.
   - ANCHOR's `data/raw/analoggenie.jsonl` (2,950 records, from the Masala-CHAI repo) uses exactly these netlists.
     The assistant turn of record 0 equals `Dataset/100/100.cir` and record 1 equals `Dataset/1000/1000.cir`,
     line for line [V]. Every AG circuit therefore has a **textbook reference** and an **EDA re-entry reference**
     that can be joined by netlist text, with no new annotation of correspondence.
   - Device names in `Cadence<id>.png` equal the netlist names (M0…M11, I0…I6, C0/C1 for #1000) [V]. The Book
     figure uses the book's own names (M1…M8), so it needs topology-based binding.
   - Data categorisation (`Dataset/data_categorization.md`) lists, for example, ids 1–444 = Razavi, *Design of Analog
     CMOS ICs* 2nd ed. (single-stage, differential, mirrors, op-amps, bandgap, SC, oscillators, PLL), and 445–… =
     Razavi, *RF Microelectronics* 2nd ed. [V].
   - Caveats:
     - Cadence screenshots are re-entries by the dataset authors and are not always clean (#1000 has long
       vertical feeds and boxed transmission gates).
     - The textbook figures are probably in LLM training data.
     - Both are images only, so device centres must be extracted (OCR of instance labels, or a symbol detector).
2. **SGAnalog** (Li & Ding, arXiv 2610.03934, NeurIPS 2026 AI-for-Chip-Design workshop) is a released,
   literature-backed source of **native human xschem drawings with exact coordinates** [V].
   - Source: human-designed Tiny Tapeout analog projects, pinned to the shuttle commit; mostly sky130.
   - Scale: 1,448 schematics, 933 circuits, 425 top-level designs, **273 distinct by netlist graph**.
     Tiers: 164 trivial / 161 small / 78 medium / 20 large / 2 very large.
   - Each `circuits/<slug>/` ships `.spice` + `.svg` + `.png` generated from the same `.sch`.
     `data/circuits.csv` gives repo URL, commit and `.sch` path, so the original `.sch` (exact coordinates) can be
     fetched and parsed by ANCHOR's xschem reader.
   - Licence: Apache-2.0 (144 repos verified). Task 1 is scored by exact device–net graph isomorphism
     (D/S interchangeable).
   - Finding relevant to label metrics: removing author net labels cut claude-opus-5's exact isomorphism from
     51.5% to 36.4% with structural F1 unchanged. Labels act as visual anchors for connectivity tracing.
3. **ALIGN provenance** (answers "where do the ALIGN circuits and drawings come from") [V, git history via GitHub API]:
   - **Origin.** ALIGN examples are designer test cases from the joint UMN / TAMU / Intel Labs team. The D&T 2021
     paper groups them as low-frequency analog, wireline, wireless and power delivery. They are not taken from a
     textbook figure set.
   - **Literature lineage.** Some topologies have one: the double-tail sense amplifier is Schinkel et al., ISSCC
     2007; the high-speed comparator is a "modified StrongARM latch" (README; cf. Razavi, SSC Magazine 2015).
   - **Image history.**
     - `high_speed_comparator.png`: committed 2019-11-27 by Soner Yaldiz (Intel). Its device and net names (mp0…,
       vx/vxx/vy/vyy) match the **2019 netlist** (commit 9f2c76e4). The current netlist was renamed in 2020–21
       (vin_d/vin_o/…; mn0 = tail) and resized. My hand check finds the topology unchanged.
       **Implication:** use topology-based binding; the image's nf annotations do not equal current parameters.
     - `double_tail_sense_amplifier.pdf`: Visio 2019, PDF author Meghna Madhusudan, committed 2022-01-19.
       Reading the 220-dpi render: the image's MLOADN sits on the DIP side, while the netlist's `MLOAD_N` drains DIN.
       The two load names are therefore swapped relative to the netlist. They are mirror counterparts, so this is an
       automorphic relabelling. Name-based scoring flips τ_x for that pair; an orbit-aware binding removes the
       problem. **To be checked against the round-4 annotations**, which LOG.md says match "modulo underscores".
     - `switched_capacitor_filter.PNG`: committed 2022-01-14 by kkunal1408. Names (C0–C9, M0–M14, net60–net72)
       match the netlist.
     - `telescopic_ota/schematic.PNG`: committed 2021-02-15 by kkunal1408. M1–M10 match.
     - The SC-filter netlist header reads "Generated for: hspiceD … Design library name: ALIGN_circuits_ASAP7nm",
       so a Virtuoso schematic exists but is not public.
   - **New reference source beyond ALIGN-Ref.** The older repo `ALIGN-analoglayout/2019-01-ALIGN` (Jan 2019 demo)
     contains **native Cadence Virtuoso schematic screenshots** with Spectre netlists exported from Virtuoso
     (library "EnergyHarvesting", Nov 2018) [V]:
     - A3 clocked comparator (with NOR SR latch);
     - A4 non-overlapping clock generator;
     - PM1 charge pump (for an LDO);
     - SC-filter test bench `schematic_switched_cap.PNG`;
     - telescopic OTA `schematic_ota.PNG`.
     Device names in the screenshots equal the netlist names.
   - These give extra designer drawings and, for the telescopic OTA and SC filter, **multiple independent drawings of
     the same circuit**: ALIGN-public PNG, 2019 Virtuoso screenshot, CircuitsDatabase PNG. That is a ceiling source.
4. **Validated similarity measures exist, and they favour order and neighbourhood relations over distances and
   clusters.**
   - Bridgeman & Tamassia (JGAA 2002) ran a 103-student study of 20+ similarity measures between two orthogonal
     drawings. Ranked best: **orthogonal ordering, ranking (counts of points right-of / above), λ-matrix,
     nearest-neighbour-within**. Ranked worst: **Hausdorff distance and clustering-neighbourhood measures**.
     Even the best measures matched human choices <50% on the rotation task [V, full text].
   - ANCHOR's τ-b is a ranking-type measure, which is supported. ANCHOR's ARI_row/col is cluster-based, which is
     not supported by this study and should be validated or replaced (§3).
5. **VLM judges of layout quality are not interchangeable with humans.**
   - Di Bartolomeo et al. (CGF 2026) replicated foundational graph-readability studies with AI "participants". AI
     and human preferences differ [V-meta, abstract-level].
   - Miller et al. (TVCG 2026): MLLMs given human training material match expert humans on stress perception [V-meta].
   - MLLM-as-a-Judge (ICML 2024): pairwise comparison agrees with humans; absolute scoring and batch ranking diverge [V-meta].
   - Wang et al. (ACL 2024): strong position bias [V-meta].
   - Topic A notes MultModLM's LLM-judge vs human κ ≈ 0.
   - **Use VLMs only as pairwise, order-swapped, anchor-calibrated judges, and only as a secondary instrument.**

---

## 1. Datasets with netlist ↔ human-drawn schematic correspondence

### 1.1 Comparison table (new or corrected entries; see Topic A §4/§8 for the rest)

| Source | Drawing type | Netlist link | Coordinates | Size | Licence / access | Fit for ANCHOR |
|---|---|---|---|---|---|---|
| **AnalogGenie Dataset** (xz-group) [V] | Textbook figure (`Book`) + Virtuoso screenshot (`Cadence`) | `.cir` exported from the Virtuoso entry; names match the Cadence image | Image only (pixel) | 2,949 with both | MIT (repo) | **High.** Two references per AG circuit; joins ANCHOR's jsonl by netlist text; built-in ceiling (Book vs Cadence) |
| **SGAnalog** (Li & Ding 2026) [V] | Native xschem `.sch` (human, fabricated) | `.spice` from the same `.sch` | **Exact** (`.sch`; also `.svg`) | 273 distinct top-level graphs (425 designs) | Apache-2.0; github.com/Li-Yueting/SGAnalog | **High** as a held-out native set. Overlap with ANCHOR's NSX candidate pool must be checked. "Duplicates" are mostly copies or forks (§1.3) |
| **ALIGN-public/examples** images [V] | Visio/PowerPoint-style publication drawings | Names match except the comparator (2019 names) and the double-tail loads (swapped) | Image | 4 distinct | BSD-3 (repo) | Already in ALIGN-Ref (DEV) |
| **ALIGN CircuitsDatabase** (pinned git store) | Designer images | per circuit | Image | 5 TEST + ceiling | BSD-3 | Already in ALIGN-Ref (TEST) |
| **2019-01-ALIGN** (ALIGN-analoglayout) [V] | **Native Virtuoso screenshots** | Spectre netlists exported from Virtuoso; names match | Image | 3 cells + SC-filter TB + OTA | no LICENSE file seen (UNVERIFIED) | Medium. Extra designer drawings and multi-drawing ceilings for telescopic OTA and SC filter |
| **iic-jku/analog-circuit-design** [V] | Native xschem, IHP SG13G2, teaching-quality | xschem netlisting | **Exact** | about 50 `.sch` (many test benches; about 15–20 distinct DUTs, UNVERIFIED count) | Apache-2.0 | Medium–high. Clean "teaching" drawings: current mirrors, 5T/improved OTA, bandgaps |
| IHP-Open-PDK `libs.tech/xschem` examples [V repo] | Native xschem | xschem | Exact | small | Apache-2.0 | Development pool (already in ANCHOR's plan) |
| AMSnet 1.0 (LAD 2024) [V-meta] | Textbook/competition images | heuristic netlists | Image | 792–894 | GPL-3.0 zip at github.com/AMS-Net/ams-net.github.io [V repo tree: one zip] | Low–medium; netlist quality UNVERIFIED |
| AMSnet 2.0 (ICLAD 2025) [V] | Razavi textbook + 2024 China Postgraduate IC Innovation Competition | Spectre netlists; OA schematics | bbox + rotation + wire segments | 2,686 | "open-sourced upon acceptance"; **not found public** | High if released |
| AMSnet-KG (TODAES 2025) [V-meta] | schematics + netlists + KG annotations | — | — | — | "open-sourced upon publishing" | Low |
| AMSnet-q (arXiv 2605.01404) [V] | 739 AMSnet 1.0 schematics → automatic netlists + simulation labels | auto | — | 105 topologies | — | Low (labels, not drawings) |
| AnalogRetriever (arXiv 2604.23195) [V] | Masala-CHAI images | **repaired netlists, compile 22% → 100%** | Image | — | "will be released" | Medium if released (cleaner Masala-CHAI pairs) |
| Image2Net (ISEDA 2025) [V-meta] | analog IC diagrams, multiple styles | 104 human-verified netlists ("golden") | boxes + orientation | 2,914 | Apache-2.0 (LAD021/ci2n_datasets) | Medium (Topic A) |
| CGHD (ICDAR'21 workshops + Zenodo v15) [V-meta] | Hand-drawn (31 drafters) | graph annotations | bbox + rotation | 3,269 images of a small set of circuits | open (Zenodo) | Low for IC style. Note: many drafters draw the **same** circuit, which is a natural inter-drafter variability set |
| Circuits-LTSpice; ADI LTspice demo set | Native `.asc` | extracted | Exact | 117 / 3,460 | GitHub / vendor | Already used (round 2) / Weave's corpus |
| open-schematics (HF `bshada/open-schematics`) [V card] | KiCad / Eagle / Altium (board level) | kiutils JSON (KiCad only) | Exact (KiCad) | 10K–100K rows | CC-BY-4.0, but upstream licences vary (KiCad forum objected) | Low for analog-IC conventions; useful for label-style and grid statistics |
| SchGen dataset (Microsoft) [V repo] | KiCad (SparkFun) | KiCad | Exact | about 2.1k (Topic A) | CC BY-SA 4.0 | Low (PCB) |
| PCBnet (ICLAD 2026 accepted) [V] | 300+ real PCB schematics | SPICE | pin/wire annotations | 50k components | not listed | Low (PCB) |
| OmniSch (arXiv 2604.00270) [V] | 1,854 real PCB schematics | spatially weighted netlist graphs | grounded boxes | — | — | Low (PCB); evidence that LMMs are brittle at layout-to-graph parsing |

### 1.2 Per-source notes

**AnalogGenie dataset (as a GT source)**
- Paper: J. Gao, W. Cao, J. Yang, X. Zhang, "AnalogGenie: A Generative Engine for Automatic Discovery of Analog
  Circuit Topologies", ICLR 2025 [V-meta]. Problem: topology generation. Its data section (3,350 topologies from
  textbooks and papers, entered into an industry tool) is covered in `llm_analog_design.md` §3.2.
- The **GT value comes from the repo layout**, which the paper does not advertise:
  - `Book<id>.png` = figure crop;
  - `Cadence<id>.png` = Virtuoso screenshot;
  - `Pagenumber<id>.txt` = page or paper reference (traceable provenance);
  - `Port<id>.txt` = port list.
- Inspected #100: a 3-element current source (`M0 (IOUT1 net4 VSS VSS) nmos4`, R0, R1; page 135).
- Inspected #1000: Razavi page 378, an SC CMFB circuit:
  - the book figure is symmetric, with M5–M8 on the left and M1–M4 on the right, VDD on top and VSS at the bottom;
  - the Cadence re-entry keeps the left/right columns and the rails but routes long feeds and uses boxed
    TRANSMISSION_GATE sub-cells.
  - So the two references agree on the arrangement and differ in routing and abstraction. That is the kind of
    "ceiling" variation a metric should tolerate.
- **How to use it:**
  - (a) Join on the netlist text: records are in lexicographic folder order, but join by content.
  - (b) Extract device centres from `Cadence<id>.png` by OCR of the instance labels, which equal the netlist names;
    validate a sample by hand.
  - (c) Bind Book devices by topology, using the verified isomorphism from a reader (Image2Net/Netlistify/SINA-style,
    or a VLM plus graph matching), or by hand for a stratified subset.
  - (d) Report gen-vs-Book, gen-vs-Cadence and Book-vs-Cadence (the ceiling).
- Risks:
  - Contamination of textbook figures. Masala-CHAI and AnalogGenie data are on GitHub and Hugging Face.
  - Cadence screenshot quality varies; apply a quality screen (ANCHOR's `wired_pin_share` and a reviewer check).
  - Images give centres and rotations, not exact pins.

**SGAnalog**
- Paper: Y. Li, W. Ding, "SGAnalog: An End-to-End Circuit Benchmark from Open-Source Silicon Tapeouts",
  arXiv 2610.03934 (Oct 2026), accepted at the NeurIPS 2026 AI for Chip Design workshop [V].
- Problem: memorisation versus capability, and whether outputs work under defined process and test conditions.
- Method:
  - index the Tiny Tapeout shuttles (4,572 projects, 237 analog), clone the pinned commits, verify licences;
  - export PNG/SVG/SPICE from the same `.sch` in a pinned IIC-OSIC-TOOLS container (ngspice 45.2, sky130A);
  - deduplicate by netlist graph;
  - add text-blinded renders (`*.blind.svg`).
- Tasks:
  - (1) schematic image → netlist, scored by device–net bipartite-multigraph isomorphism, structural F1 and W/L
    accuracy;
  - (2) sizing, scored by the mean of min(r, 1/r) metric ratios against the human design.
- Results (66 transcription tasks, 7 models): best exact isomorphism 56.1% (claude-fable-5); sharp drop from the
  small to the medium tier.
- Limitations: mostly sky130; keyword-based class labels; sizing only for leaf cells; the commit-date analysis is
  descriptive; some models refuse sizing prompts.
- **Relevance:**
  - first literature source of human, native-EDA analog drawings that are released and licence-checked at scale;
  - exact coordinates via `.sch`;
  - the label-removal result supports measuring label style as a machine-readability factor.
- Overlap with ANCHOR: the NSX-v1 plan mirrors public open-source xschem repos, including TT-style projects. Check
  hashes before claiming a "locked new-source" test.

**ALIGN-public examples and 2019-01-ALIGN.** See §0 item 3. Also:
- ALIGN DAC 2019 (Kunal et al., DOI 10.1145/3316781.3323471) [V-meta].
- ALIGN D&T 2021 (Dhar et al., DOI 10.1109/MDAT.2020.3042177) [V, text read]:
  - team: UMN, TAMU, Intel;
  - flow: unannotated SPICE → GDSII;
  - shown circuits: CM-OTA with bias, SC filter containing the OTA, ADC, band-pass filter, SC DC-DC, equalizer,
    optical receiver;
  - Table 3: wireline circuits compared with hand-crafted manual layouts.
  - It states that "between textbooks and research papers, there are well over 100 widely used OTA topologies".
    The examples are therefore designer test cases, not figure reproductions.
- The schematic PNG/PDFs in `examples/` were added later (2019–2022) as README illustrations. They are drawn in
  publication style (Visio/PowerPoint) and annotated with blocks ("Differential pair", "Current Mirror") and matching
  hints ("MD: CC Matching"). They are **not** the Virtuoso schematics from which the netlists were exported.
  - Design consequence: ALIGN-Ref measures agreement with **publication-style** designer drawings.
  - 2019-01-ALIGN adds **EDA-style** designer drawings: denser, testbench sources, pins at the left, NOR/NAND/INV
    sub-cell symbols.
  - Report the two styles separately.

**iic-jku/analog-circuit-design** [V repo]
- H. Pretl's (JKU) hands-on analog design course, IHP SG13G2, Apache-2.0, active (pushed 2026-10-14).
- About 50 `.sch` files, for example `current_mirror.sch`, `current_mirror_improved.sch`, `bandgap_simple.sch`,
  `bandgap_banba.sch`, `ota-5t*`, `ota-improved*` and `measurement_amplifier.sch`.
- Many are test benches; the distinct DUT count is UNVERIFIED.
- These are **textbook-quality native drawings with exact coordinates and a PDK**, a good small "clean designer"
  stratum.
- Mainly useful for convention statistics and as a DEV pool, since the course material is public and well known.

**KiCad corpora (open-schematics, SchGen, PCBnet, OmniSch).**
- These are board-level drawings: IC symbols, connectors, net labels.
- They do not represent analog-IC transistor conventions (PMOS over NMOS, mirrored differential halves).
- Use them only for generic statistics: grid use, label-versus-wire ratio, symbol orientation priors.

**Textbook-derived sets.**
- Masala-CHAI: 7,500 claimed; 1,815 images in the repo; netlists were GPT-derived and only partly valid.
  AnalogRetriever reports a 22% compile rate before its repair.
- AMSnet: Razavi textbook plus a competition.
- AnalogGenie: Razavi and other texts, with page numbers.
- Textbook figures are curated publication drawings, so they are an upper bound on readability, not a typical
  designer's working schematic.

### 1.3 Ceiling (inter-drawer agreement) sources

The DF metric needs ref-vs-ref agreement to be interpretable. Available ceiling material:
- **AnalogGenie Book vs Cadence:** up to 2,949 pairs (different drawers, different tools).
- **ALIGN multi-drawing circuits:** telescopic OTA (examples PNG, 2019 Virtuoso `schematic_ota.PNG`,
  CircuitsDatabase PNG); SC filter (examples PNG, 2019 Virtuoso TB, CircuitsDatabase PNG); CM-OTA
  (CircuitsDatabase + Generalized_Testbenches `cm_ota.png`, already planned).
- **CGHD:** many drafters redraw the same circuits by hand. This measures inter-drafter variance, not IC style.
- **SGAnalog `data/duplicates.csv`:** 43 duplicate groups, 25 spanning more than one GitHub owner, 13 of those with
  ≥5 actives (this session's count) [V].
  - **Caution:** many are copies or forks of the same file (e.g. `tt_asw_3v3` across mattvenn/andrewkkang/
    TinyTinfoil; `pad_model` across 12 owners).
  - Before treating a group as independent redraws, compare the `.sch` hashes or geometry. Expect few true redraws.

---

## 2. Metrics: literature

### 2.1 Comparing a drawing with a reference drawing (layout similarity, mental map)

**S. Bridgeman, R. Tamassia, "A User Study in Similarity Measures for Graph Drawing", JGAA 6(3):225–254, 2002
(GD 2000 version: LNCS 1984)** [V, full text read]
- Problem: which formal similarity measure between two drawings of (nearly) the same graph matches human perception.
- Measures:
  - **degree of match:** Hausdorff, maximum distance;
  - **position:** average distance, nearest-neighbour-between (weighted and unweighted);
  - **relative position:** orthogonal ordering (constant- and linear-weighted, using compass-direction changes
    between point pairs), **ranking** (change in the number of points right-of and above each point), λ-matrix,
    average relative distance;
  - **neighbourhood:** nearest-neighbour-within, ε-clustering, separation-based clustering;
  - **edges:** shape.
- Alignment: scale is fixed from the common orthogonal grid; translation minimises squared distance between
  corresponding points.
- Study: 103 students (Brown CS course). Base drawings: 20 graphs with 30 vertices from a standard test suite,
  modified with InteractiveGiotto. Tasks:
  - rotation: pick which of 8 orientations, i.e. 4 rotations × flip, looks most like the base;
  - ordering: pick the more similar of two drawings;
  - difference: find the added vertex (response time).
- Results:
  - No single best measure. The angle-sensitive relative-position measures (orthogonal ordering, ranking, λ-matrix)
    and nearest-neighbour-within performed significantly better than Hausdorff, maximum distance and the clustering
    measures. They are ranked "best".
  - Average distance and weighted NN-between form the second tier.
  - Even the best measures chose the right rotation <50% of the time.
  - Questionnaire: people judge similarity by relative positions, the outline of the drawing, and clusters.
- Limitations: students, not domain experts; abstract graphs, not schematics; a one-vertex difference.
- **ANCHOR use:** this is the best available validation of reference-similarity measures for **orthogonal** drawings.
  It supports τ-b (ranking-like), suggests adding orthogonal-ordering and kNN-within agreement, and argues against
  Hausdorff and cluster-membership measures.

**S. Bridgeman, R. Tamassia, "Difference Metrics for Interactive Orthogonal Graph Drawing Algorithms", JGAA 4(3):47–74,
2000** [V-meta]. A framework for defining and validating difference metrics between two drawings of the same graph;
the precursor study.

**K. Misue, P. Eades, W. Lai, K. Sugiyama, "Layout Adjustment and the Mental Map", JVLC 6(2):183–210, 1995** [V-meta]
- Defines mental-map models: **orthogonal ordering** (preserve the left/right and above/below relation of every node
  pair), **proximity relations**, **topology**.
- Orthogonal-ordering preservation is the standard constraint in layout adjustment (e.g. arXiv 1502.03847).
- **ANCHOR use:** its "orthogonal order agreement" is exactly a 2-D, pairwise version of ANCHOR's per-axis τ-b.

**K. A. Lyons, H. Meijer, D. Rappaport, "Algorithms for Cluster Busting in Anchored Graph Drawing", JGAA 2, 1998**
[V-meta]. Introduces layout-stability measures used in mental-map work.

**H. C. Purchase, E. Hoggan, C. Görg, "How Important Is the 'Mental Map'?", GD 2006, LNCS 4372 (2007)**;
**D. Archambault, H. C. Purchase, "The 'Map' in the Mental Map: Experimental Results in Dynamic Graph Drawing",
IJHCS 2013**; and "Mental Map Preservation Helps User Orientation in Dynamic Graphs", GD 2012 [V-meta]
- Mental-map preservation helps users orient themselves and locate nodes, though the effect on other tasks is mixed.
- **ANCHOR use:** this is the human-factors argument for why agreement with a designer's familiar arrangement matters.
  An engineer who knows the textbook drawing finds things faster in a drawing that preserves its relative order.
  Cite it as motivation, not as proof.

**J. C. Gower, "Generalized Procrustes Analysis", Psychometrika 40, 1975; R. Sibson, "Studies in the Robustness of
Multidimensional Scaling: Procrustes Statistics", JRSS-B 40(2), 1978** [V-meta]
- Procrustes statistic: residual after optimal translation, rotation (or reflection) and isotropic scaling.
- Used as loss and metric by **DeepDrawing** (Wang et al., TVCG 26(1), 2020) [V-meta; Topic A §6.3]. Its reported
  values were 0.19 vs 0.23 (ForceAtlas2 set) and 0.21 vs 0.34 (PivotMDS set); which number belongs to which method
  is UNVERIFIED.
- For schematics, **rotation must not be factored out**, because VDD-on-top is semantic. Allow only translation,
  isotropic scale and, optionally, a left/right reflection.
- Distance-based measures were second-tier in Bridgeman & Tamassia. Use Procrustes only as a secondary,
  comparable-to-literature number.

**J. F. Kruiger, P. E. Rauber, R. M. Martins, A. Kerren, S. Kobourov, A. C. Telea, "Graph Layouts by t-SNE", CGF
36(3):283–294, 2017** [V, definition read]
- **Neighbourhood preservation:** for each node, the Jaccard-style overlap between its graph neighbourhood
  N_G(x, r_G) and the k_i nearest layout neighbours, with k_i = |N_G|, averaged over nodes; r_G = 2 in the tables.
  It follows Gansner, Hu & North (maxent-stress, TVCG 2013).
- **ANCHOR use:** two variants.
  - Reference-free: graph neighbourhood vs drawing neighbourhood, i.e. "are electrically adjacent devices drawn
    near each other".
  - Reference-based: kNN in the generated drawing vs kNN in the reference. This is Bridgeman's validated
    nearest-neighbour-within.

**P. Eades, S.-H. Hong, A. Nguyen, K. Klein, "Shape-Based Quality Metrics for Large Graph Visualization", JGAA 2017**
[V-meta; content from memory, flagged]. Compares a proximity graph of the drawing (e.g. Gabriel or RNG) with the
input graph. Reference-free faithfulness; less relevant for small schematics.

**S. Domrös, R. von Hanxleden, "Diagram Control and Model Order for Sugiyama Layouts", Diagrams 2024
(arXiv 2406.11393)** [V-meta]
- Argues that automatic layout loses the user's **secondary notation** and uses the textual model order to
  preserve it.
- **ANCHOR use:** a precedent for treating the designer's arrangement as information to preserve. Also a warning:
  netlist line order can leak designer intent. ANCHOR already enforces order invariance (I8 §4.9).

**Learned layout-quality and preference models**
- **M. Klammler, T. Mchedlidze et al. (3 authors), "Aesthetic Discrimination of Graph Layouts", GD 2018 (LNCS);
  JGAA 2019** [V-meta; third author and content UNVERIFIED]. Learns to say which of two layouts is better.
- **H. Haleem et al., "Evaluating the Readability of Force Directed Graph Layouts: A Deep Learning Approach", IEEE
  CG&A 2019** [V-meta]. A CNN predicts readability metrics from layout images.
- **P. Zhang, X. Li, X. Wang, H.-W. Shen, Y. Hu, "Beauty in the Eye of AI: Aligning LLMs and Vision Models with
  Human Aesthetics in Network Visualization", arXiv 2604.03417 (2026)** [V, abstract].
  - Human preference labels from 27 participants choosing among layouts of the same graph.
  - LLMs, with few-shot prompting, varied input formats and confidence filtering, reach human-human agreement
    levels. Trained vision models are comparable.
  - The number of graphs and the agreement numbers were not on the abstract page. A search snippet mentions
    11,531 graphs (UNVERIFIED).
  - **ANCHOR use:** a possible route to a calibrated preference judge, but only for generic network aesthetics.

**Document and graphic layout similarity (adjacent field; for unlabeled or partly matched element sets)**
- DocSim in READ (Patil et al., CVPRW 2020) and Max-IoU (Kikuchi et al., ACM MM 2021) [V-meta]. These compare element
  sets by box overlap after matching.
- **ANCHOR use:** they matter only where device correspondence is unavailable, e.g. Book images before binding.
  With the verified binding available, relational metrics are preferable.

### 2.2 Diagram readability (reference-free) — additions to survey D §2.5

- **H. C. Purchase, C. Pilcher, B. Plimmer, "Graph Drawing Aesthetics—Created by Users, Not Algorithms", TVCG
  18(1):81–92, 2012** [V-meta + abstract]. People laying out graphs remove crossings first, and **grid alignment of
  nodes and edges** also matters. This supports row/column alignment as a *human-made* property.
- **F. van Ham, B. Rogowitz, "Perceptual Organization in User-Generated Graph Layouts", TVCG 14(6), 2008** [V-meta].
  Users cluster and space groups; grouping is part of human layouts.
- **W. Huang, P. Eades, S.-H. Hong, "Measuring Effectiveness of Graph Visualizations: A Cognitive Load
  Perspective", Information Visualization 2009** [V-meta]. Effectiveness combines accuracy, time and mental effort.
- **W. Huang, P. Eades, S.-H. Hong, "Larger Crossing Angles Make Graphs Easier to Read", JVLC 2014** [V-meta].
  - Path tracing slows when crossings form small angles. An eye-tracking precursor is W. Huang, arXiv 0810.4431.
  - Orthogonal schematics have only 90° crossings, so the crossing *count* still matters, but each crossing costs
    less than in straight-line drawings.
  - This argues for weighting a wire crossing below a crossing-induced tracing error, and for counting junction
    and crossing ambiguity separately.
- Purchase 1997/2002, Ware 2002, Welch & Kobourov 2017 and Mooney 2024: see survey D. Mooney et al. show that many
  metrics are redundant, so pick a non-redundant subset. The same correlation analysis should be run on ANCHOR's
  metrics (§3.4).

### 2.3 Schematic-specific conventions (standards, textbooks, style guides)

| Source | What it says (verified parts only) | Status |
|---|---|---|
| P. Horowitz, W. Hill, *The Art of Electronics*, 2nd ed., App. E "How to Draw Schematic Diagrams" (1989) | dot = connection, no dot = crossing; never 4 wires at one point; signals left→right; positive voltages up; use supply and ground symbols instead of wiring to rails; label everything | [V] (xcircuit mirror, survey D) |
| I. McNally, "Drawing Circuit Schematics", Univ. Southampton course note (2003) | readability is not ensured by a passing schematic check; use hierarchy; **join by name (labels) to avoid spaghetti wiring**; signal flow left→right, inputs left, outputs right, arrows only where flow breaks this; reduce crossovers; avoid solder dots and bridges (written for digital IC, "applies equally") | [V] (page read) |
| T. J. Sobering, "Guidelines for Drawing Schematics", K-State EDL Technote 8 (rev. 2014) | practitioner guide; cites H&H App. E | [V-meta] (search snippet only) |
| IEC 61082-1:2014, *Preparation of documents used in electrotechnology — Part 1: Rules* | ToC has §7.1.1 "Flow of energy, signal, etc." under diagram rules; content not read (paywalled) | [V-meta] (ToC via vendor preview) |
| IPC-2612 (2010), electronic diagramming documentation (schematic and logic descriptions); IPC-2612-1 (symbol generation) | scope: documentation requirements for schematic/logic diagrams, including circuit flow; symbols on a Cartesian grid for automated diagramming | [V-meta] |
| ASME Y14.44-2008 (reference designations); IEEE Std 315 (graphic symbols) | naming and symbols, not layout | [V-meta] / UNVERIFIED details |
| Cadence US 7,917,877; Mentor US 8,504,953 (survey D) | template recognition of mirrors and diff pairs; power to top, ground to bottom; current-flow ordering | [V] |
| Razavi, *Design of Analog CMOS ICs*; Baker, *CMOS Circuit Design, Layout, and Simulation* | conventions are **implicit in figures**, not stated as rules (UNVERIFIED that either book states drawing rules) | UNVERIFIED |

**Recommendation:** do not cite textbooks as rule sources. **Measure the conventions empirically** on reference corpora:
- AnalogGenie Book images (Razavi figures), AnalogGenie Cadence screenshots, SGAnalog xschem, and LTspice;
- report each rule's designer compliance rate with a confidence interval;
- reuse the gate already pre-registered in I8 §4.8: a rule counts as a "designer convention" only if compliance
  ≥ 0.90 and the lower 95% bound ≥ 0.80.
- Round-3 LTspice values already show that `stack_aligned` (0.45) and `flow_down` (0.875) are **not** universal.

### 2.4 Human and VLM judging protocols and their validity

| Work | Finding relevant to ANCHOR | Status |
|---|---|---|
| S. Di Bartolomeo, …, W. Didimo, F. Montecchiani, "Do Graph Drawing Aesthetics Matter for AI? A Replication of Foundational Studies in Graph Readability", CGF 2026 (DOI 10.1111/cgf.70436) | Replicates foundational human readability studies (Purchase-style) with AI as the participant. AI and human preferences differ, so VLM accuracy is not a proxy for human readability | [V-meta]; abstract-level; full text 403 |
| W. Didimo, F. Montecchiani, T. Piselli, "GD4LLM: How Layout Quality and Prompting Influence LLM Understanding of Graph Drawings", TVCG 2026 | Better human-readability metrics → better LLM task accuracy; orthogonal drawings help path-following | [V-meta] (journal version of arXiv 2505.03678) |
| J. Miller, M. Wallinger, et al., "Exploring MLLMs Perception of Network Visualization Principles", TVCG 2026 | GPT-4o and Gemini-2.5, given the human training material, judge stress like human experts and better than untrained non-experts; they use visual cues, not computed stress | [V-meta] |
| D. Chen et al., "MLLM-as-a-Judge", ICML 2024, PMLR 235 | Pairwise comparison agrees with humans; scoring and batch ranking diverge; biases and hallucinations even in GPT-4V | [V-meta] |
| P. Wang et al., "Large Language Models are not Fair Evaluators", ACL 2024 | Position bias can flip rankings; fixes are evidence-first scoring and balanced position swapping | [V-meta] |
| L. Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", NeurIPS 2023 | Position, verbosity and self-enhancement biases; high agreement with humans on pairwise tasks after mitigation | [V-meta] |
| M. T. R. Laskar et al., "Judging the Judges…", ACL 2025 Industry | Open LVLM judges reach GPT-4-level evaluation on chart tasks; positional and length biases persist | [V-meta] |
| VisJudge-Bench (ICLR 2026); "VLMs are blind" (ACCV 2024) | GPT-5 r = 0.428 with experts on chart aesthetics; VLMs fail at counting crossings and overlaps | survey D |
| MultModLM (Topic A) | LLM judge vs human κ = 0.013 / 0.000 on schematic rubric | Topic A |
| SGAnalog | Machine read-back is measurable by exact isomorphism; labels help models trace connectivity | [V] |
| HOLA (Topic A) | Protocol template: human-drawn arm, blinded ranking, Friedman + Nemenyi, comprehension tasks | Topic A |

Protocol statistics to use: Kendall 1945 τ-b with ties; Hubert & Arabie 1985 ARI; Bradley & Terry 1952 for
pairwise-preference strengths; Krippendorff α or Fleiss κ for rater agreement (classic; not re-verified here).

**Validity summary.**
- A VLM can be used:
  - (i) as a **machine reader** (read-back isomorphism, QA from netlist-derived answers): valid, because the answer
    key is exact;
  - (ii) as a **pairwise "which is closer to the reference / more designer-like" judge**, with A/B order swapping,
    evidence-first prompting and anchor calibration (ref-vs-scrambled, ref-vs-second-ref): plausible, but report
    agreement with the computed metrics.
- It should **not** give absolute 1–10 readability scores, count crossings, or stand in for human readability
  (Di Bartolomeo 2026; MultModLM).
- ROUND3_DECISIONS U2 removed the human study, so the paper cannot claim human readability. A reference-based metric
  validated by the methods in §3.4 is the honest substitute.

---

## 3. Recommended reference-based metric suite for analog schematics with few references

Design principles drawn from §2:
- relational and scale-free (Bridgeman & Tamassia; Misue);
- chance-corrected (own-slot permutation null, already in ANCHOR);
- symmetry-aware: automorphic relabellings are electrically identical;
- reflection-aware only in x;
- multi-reference with an explicit inter-drawer ceiling;
- validated without a human study by metamorphic and convergent tests;
- pixel metrics avoided (Schemato MSSIM depends on the renderer's style).

### 3.1 Correspondence (prerequisite)
- Bind generated devices to reference devices through the **verified netlist isomorphism** (ANCHOR `binding.py`),
  not by names. ALIGN shows two name failures: the comparator image uses 2019 names, and the double-tail loads are
  swapped.
- Enumerate the automorphism orbit (capped; `binding.orbit` exists). Report:
  - **DF_max** over the orbit: primary, because the generator should not be penalised for an arbitrary but
    equivalent labelling;
  - **DF_min**: diagnostic.
- Collapse reference abstractions (op-amp triangle, inverter gate, switch glyph, sub-cell box) to centroids
  (`align_to_reference` exists). Report **coverage** = matched devices / reference devices.

### 3.2 Metric components (computed on pitch-normalised device centres; tie tolerance as in `designer_fidelity`)

| ID | Metric | Definition | Null / ceiling | Literature basis | Status in ANCHOR |
|---|---|---|---|---|---|
| R1 | Order agreement | Kendall τ-b per axis on clustered ranks; x reflection-invariant \|τ_x\| | own-slot E = 0; ref-vs-ref | B&T "ranking" (best tier); Misue orthogonal ordering | exists (`tau_x_inv`, `tau_y`) |
| R2 | **Orthogonal-order agreement** | over device pairs not tied in the reference: share whose 8-sector compass relation (with tolerance band) matches; x-mirror variant takes the max over identity and E↔W swap | own-slot permutation | B&T constant-weighted orthogonal ordering (best tier); Misue 1995 | **add** (2-D pairwise; captures diagonal relations τ misses) |
| R3 | **kNN-within agreement** | mean over devices of \|kNN_gen(i) ∩ kNN_ref(i)\| / k, k = min(3, n−1) | ≈ k/(n−1) analytically, or permutation | B&T nearest-neighbour-within (best tier); Kruiger 2017 | **add** (proximity/grouping without clustering thresholds) |
| R4 | Mirror-pair F1 + common axis | designer-drawn mirrored pairs (pin geometry) recovered with the same axis orientation | content-free baselines | Welch–Kobourov (symmetry matters); analog matching practice | exists (`pair_f1`, `coaxial`) |
| R5 | Row/column co-membership | prefer **pair-counting F1 of the "same row" / "same column" relation** to ARI; keep ARI for continuity | own-slot; ARI E = 0 | Purchase 2012 (grid alignment is human-made); B&T warn against cluster-membership similarity | exists as ARI. **Revise:** ARI is unstable for n < 10 with many singletons; validate per §3.4 |
| R6 | Group arrangement | τ-b on functional-group centroids + group contiguity | ref-vs-ref | van Ham 2008; HOLA (humans group) | exists (`group_tau`, contiguity) |
| R7 | Port side + label style | port-side agreement; F1 of nets drawn as labels | content-free | McNally (join by name); SGAnalog (labels aid tracing) | exists |
| R8 | Terminal orientation | vertical order of terminal pairs per device (I8 (d)) | default-orientation baseline | rail convention (H&H, patents) | exists in `designer_metrics` |
| G1 | Procrustes R² (secondary) | translation + isotropic scale (+ optional x-reflection), **no rotation**, on matched centres | ref-vs-ref | Gower 1975; Sibson 1978; DeepDrawing | **add** for comparability only |
| — | not recommended | Hausdorff, max distance, ε-clustering, pixel MSSIM/SSIM, BLEU on file text | — | B&T (worst tier); renderer dependence | avoid as primary |

Primary scalar (pre-register before scoring TEST):
**DF\* = mean of {R1(\|τ_x\|, τ_y), R2, R3, R4, R7}**, with R5, R6, R8 and G1 reported as components.
- R2 and R3 should *replace* ARI in the scalar only if they pass the validation in §3.4 on DEV references.
  Otherwise keep the current DF and add R2/R3 as secondary.
- Because the change happens after seeing data, freeze the decision on DEV only.

### 3.3 Aggregation with few references
- **Ceiling normalisation:** DF̂ = (DF_gen − DF_null) / (DF_refref − DF_null) per circuit, where DF_refref is the
  agreement between two independent human drawings of the same circuit (AnalogGenie Book vs Cadence; ALIGN
  multi-drawing circuits; CM-OTA ceiling pair).
  - Report raw DF, the null and the ceiling with bootstrap CIs.
  - Never call a value "close to designers" without a ceiling (I8 §4.7 rule).
- **Multiple references:** with R references, report max-over-references (as in multi-reference BLEU) and the
  **within-envelope rate**: the share of circuits where DF_gen(ref_a) ≥ min_ab DF(ref_a, ref_b).
- **Pairwise relations give power:** R1–R3 use O(n²) device pairs, so even nine ALIGN references yield hundreds of
  paired relations. Test per circuit with the own-slot permutation and across circuits with a sign/Wilcoxon test,
  clustered by source (ALIGN / AG / SGAnalog).
- **Stratify by drawing style:** publication style (ALIGN examples PNGs, Book), EDA style (2019-01-ALIGN, Cadence
  screenshots, SGAnalog xschem) and teaching style (iic-jku). Designer "truth" differs by style.
- **Corpus-calibrated conventions (reference-free but designer-grounded):**
  - estimate each convention rule's rate on the reference corpora (§2.3);
  - score a generated drawing by its compliance relative to the designer rate. A drawing that is 100% compliant
    with a rule designers follow 45% of the time is not "more designer-like".
  - This uses many drawings when per-circuit references are scarce.

### 3.4 Validating the metric without a human study (pre-register; DEV references only)
1. **Metamorphic degradation ladder.** Apply controlled edits to each reference drawing:
   - (a) swap k random same-kind devices, for k = 1…n/2;
   - (b) exchange mirrored halves without mirroring;
   - (c) permute rows;
   - (d) flip vertically (must be penalised);
   - (e) flip horizontally (must *not* be penalised by reflection-invariant terms);
   - (f) a content-free random grid.

   Requirements: Spearman ρ(metric, k) ≤ −0.8 per circuit, and correct ordering
   identity > (b)/(c) > content-free.
2. **Discriminant ordering.** ref-vs-ref ≥ gen-vs-ref ≥ content-free on most circuits. If gen > ref-vs-ref, check
   for a bias toward the generator's own style.
3. **Convergent validity.** Rank methods by DF against the Book reference and against the Cadence reference
   (AnalogGenie). Kendall W across the two should be high. A metric whose method ranking flips with the reference
   is measuring the reference's idiosyncrasy.
4. **Redundancy.** Following Mooney et al. 2024, compute the metric correlation matrix across all candidate pools
   and drop components with |r| > 0.9 to another component.
5. **Machine-reader cross-check (secondary).** Measure VLM read-back exact isomorphism (SGAnalog protocol) and
   netlist-derived QA accuracy on generated vs reference drawings. Report them **separately** from DF, because
   VLM readability ≠ human readability (Di Bartolomeo 2026).
6. **VLM pairwise judge (optional).**
   - Prompt: "Which of A/B is arranged more like reference R?", with both A/B orders and evidence-first prompting.
   - Calibrate on anchor pairs (reference vs its degraded copies, where the correct answer is known).
   - Use it only if anchor accuracy ≥ 0.9, and report its agreement with DF.

### 3.5 Data plan that fits the DAC timeline (ordered by value per effort)
1. ALIGN-Ref (exists): 4 DEV + 5 TEST + ceiling.
   - Add the 2019-01-ALIGN Virtuoso drawings of the telescopic OTA and SC filter as **second references and ceiling
     pairs**.
   - Add A3/A4/PM1 to a "no-netlist-in-ALIGN-public" extra set only if their netlists parse.
2. **AG-test with Cadence references** (90 circuits; names match).
   - Extract centres by OCR of instance labels and hand-check about 20.
   - Add Book references on a stratified 30-circuit subset with manual or reader-assisted binding.
   - This is where DF̂ with a ceiling can be estimated with power.
3. **SGAnalog medium/large tier** (98 designs ≥ 15 transistors) as a native-xschem held-out set.
   - Parse `.sch` directly; check overlap with NSX; exclude test benches and copies.
4. iic-jku and IHP examples as a clean-style DEV stratum and for convention-rate estimation.

### 3.6 Answer to the round-4 goal question (§四)
- **Should real drawings be used as GT?**
  - Yes, as **references for arrangement and convention agreement, never as a unique answer.**
  - HOLA, MultModLM and the ceiling pairs show that designers disagree.
  - Electrical correctness (verified binding, netgen) stays a hard gate.
  - Reference agreement is a separate axis, normalised by inter-designer agreement.
- **Can a schematic score high on connectivity and still differ from a designer's drawing?**
  - Yes. The round-4 LOG already observes this on the double-tail SA and SC filter, where J and visibility gates are
    blind.
  - Bridgeman & Tamassia's results explain why: crossing/bend totals are global counts that do not encode relative
    order or neighbourhoods, which are what humans use to judge "same drawing".

---

## 4. Per-paper records (condensed; fields per task brief)

**SGAnalog** — Y. Li, W. Ding; arXiv 2610.03934, NeurIPS 2026 AI4Chip workshop [V].
- Problem: recall vs capability; simulation-grounded scoring.
- Innovation: pinned human tapeout sources; image and netlist from the same `.sch`; blinded renders; commit-date
  cutoff analysis.
- Method: harvest → container → render → deduplicate → tasks.
- Data: 273 distinct designs.
- Metrics: exact isomorphism, structural F1, W/L accuracy, sizing min(r, 1/r).
- Results: best iso 56.1%; labels matter (51.5 → 36.4%).
- Limitations: sky130-centric; leaf sizing only.
- Code: github.com/Li-Yueting/SGAnalog (Apache-2.0).

**AnalogGenie (dataset view)** — J. Gao et al.; ICLR 2025 [V-meta paper; V repo].
- GT assets per circuit: Book/Cadence/page/port.
- Limitations as a GT: images only; contamination; re-entry quality.
- Code: github.com/xz-group/AnalogGenie (MIT).

**AMSnet 2.0** — Y. Shi, Z. Tao, Y. Gao, L. Huang, H. Wang, Z. Yu, T.-J. Lin, L. He; ICLAD 2025, DOI
10.1109/ICLAD65226.2025.00014 [V].
- Problem: image→netlist robustness and the lack of schematic data.
- Innovation: segmentation-based net detection that also recovers positions; OA reconstruction.
- Data: 2,686 circuits (Razavi + competition).
- Metrics: netlist F1 under the best name permutation (90.19/84.17/80.39 easy/medium/hard).
- Limitations: reconstruction not quantified; 200 test schematics; **dataset not public** (paper: "upon acceptance").
- Code: labeling platform only.

**AMSNet** — Z. Tao et al. (11 authors); IEEE LAD 2024, DOI 10.1109/LAD62341.2024.10691781 [V-meta].
Dataset zip (GPL-3.0) at github.com/AMS-Net/ams-net.github.io [V].

**AMSnet-KG** — Y. Shi et al. (12 authors); ACM TODAES 2025, DOI 10.1145/3736166 [V-meta].
Knowledge-graph-annotated schematics and netlists for RAG topology generation.

**AMSnet-q** — Z. Zhang et al.; arXiv 2605.01404 [V]. Automatic image→netlist→testbench→simulation labelling of
739 AMSnet schematics: 105 topologies, 89,789 labelled configurations.

**AnalogRetriever** — Y. Wang, L. Li, Y. Lai, J. Wang, Y. Lu; arXiv 2604.23195 [V].
- Tri-modal (schematic / netlist / description) retrieval.
- Repairs Masala-CHAI netlists (compile 22% → 100%).
- R@1 75.2%; helps AnalogCoder as RAG.
- Code "will be released".

**PCBnet** — Z. Huang et al. (18 authors); arXiv 2608.27923, ICLAD 2026 [V].
- 300+ PCB designs, 50k components.
- Pipeline: detection, topology construction, multi-agent correction.
- mAP 94.54%, connectivity 84.47%.

**OmniSch** — T. Lu et al.; arXiv 2604.00270 [V].
- 1,854 PCB schematics.
- Tasks: grounding, diagram-to-graph, geometric weights, agentic search.
- LMMs are brittle at layout-to-graph parsing.

**SchGen** — Q. Luo, R. Ma, X. Zhang, L. Qiu; arXiv 2605.30345 [V].
- Natural language → editable KiCad via a semantic code representation (relative placement, pin-name wiring).
- Code: github.com/microsoft/SchGen (MIT); dataset on HF (SparkFun, CC BY-SA 4.0).
- See Topic A for metrics.

**PCBSchemaGen** — H. Zou et al.; arXiv 2602.00510 [V].
- A deterministic 5-layer verifier as reward plus a Thompson-sampling bandit.
- Gemma-4-31B passes 81.3% of PCBBench.
- A reference-free verifier-driven pattern akin to ANCHOR's certificate.

**Image2Net** — H. Xu et al. (13 authors); ISEDA 2025, DOI 10.1109/ISEDA65950.2025.11100581 [V-meta].
- NED metric; 80.77% success.
- github.com/LAD021/ci2n_datasets (Apache-2.0) [V repo].

**Netlistify** — C.-Y. Huang, H.-I. Chen, H.-W. Ho, P.-H. Kang, M. P.-H. Lin, W.-H. Liu, H. Ren; MLCAD 2025, DOI
10.1109/MLCAD65511.2025.11189145 [V-meta]. Best Artifact (NVIDIA page). github.com/NYCU-AI-EDA/Netlistify [V].

**SINA** — S. Aldowaish et al.; DATE 2026, DOI 10.23919/DATE69613.2026.11539285 [V-meta]; extended arXiv 2607.01609.

**CGHD** — F. Thoma, J. Bayer, Y. Li, A. Dengel; ICDAR 2021 Workshops, LNCS, DOI 10.1007/978-3-030-86198-8_2
[V-meta].
- Graph extraction: J. Bayer et al., ICPRAM 2023, DOI 10.5220/0011752600003411 [V-meta].
- github.com/DFKI/cghd.

**ALIGN** — K. Kunal et al., DAC 2019 (DOI 10.1145/3316781.3323471) [V-meta]; T. Dhar et al., IEEE D&T 2021 (DOI
10.1109/MDAT.2020.3042177) [V].
- Problem: SPICE → GDSII with no human in the loop.
- Data: designer test cases in four classes.
- Images: §0 item 3.
- Code: github.com/ALIGN-analoglayout/ALIGN-public (BSD-3); 2019 demo repo github.com/ALIGN-analoglayout/2019-01-ALIGN.

**Bridgeman & Tamassia 2002**, **Misue et al. 1995**, **Kruiger et al. 2017**, **Gower 1975 / Sibson 1978**,
**Purchase et al. 2012**, **Huang et al. 2009/2014**, **Di Bartolomeo et al. 2026**, **Miller et al. 2026**,
**Didimo et al. 2026**, **Zhang et al. 2026**, **Chen et al. 2024**, **Wang et al. 2024**: see §2.

---

## 5. UNVERIFIED / to check

- Masala-CHAI peer-reviewed venue: Crossref and Semantic Scholar gave nothing this session; keep "arXiv 2411.14299".
- Full contents of Di Bartolomeo et al. CGF 2026: which studies were replicated, and the crossing-effect numbers
  (Wiley 403).
- Zhang et al. 2604.03417: number of graphs and the agreement statistics.
- Klammler et al. and Eades et al. 2017: content summarised from memory.
- IEC 61082-1 §7.1.1: text not read. IEEE 315 and textbook (Razavi/Baker) drawing rules: not verified.
- 2019-01-ALIGN licence: no LICENSE file seen; check before redistributing images (citing them is fine).
- iic-jku: number of distinct DUT schematics.
- The double-tail MLOAD name swap: re-check against `gt_annotation/double_tail_sense_amplifier.annotator*.json`.
- SGAnalog duplicates that are true independent redraws (vs copies): needs `.sch` geometry comparison.
- AMSnet 2.0 release status: ask the authors (Lei He group).
- Whether AnalogGenie `Cadence<id>.png` drawings were drawn by one or several people (affects ceiling independence).

---

## 6. BibTeX (verified entries; DOIs from Crossref / Semantic Scholar / arXiv this session)

```bibtex
@inproceedings{gao2025analoggenie,
  title={AnalogGenie: A Generative Engine for Automatic Discovery of Analog Circuit Topologies},
  author={Gao, Jian and Cao, Weidong and Yang, Junyi and Zhang, Xuan},
  booktitle={International Conference on Learning Representations (ICLR)}, year={2025}}

@misc{li2026sganalog,
  title={{SGAnalog}: An End-to-End Circuit Benchmark from Open-Source Silicon Tapeouts},
  author={Li, Yueting and Ding, Weihang}, year={2026}, eprint={2610.03934}, archivePrefix={arXiv},
  note={NeurIPS 2026 Workshop on AI for Chip Design}}

@inproceedings{shi2025amsnet2,
  title={{AMSnet 2.0}: A Large {AMS} Database with {AI} Segmentation for Net Detection},
  author={Shi, Yichen and Tao, Zhuofu and Gao, Yuhao and Huang, Li and Wang, Hongyang and Yu, Zhiping and Lin, Ting-Jung and He, Lei},
  booktitle={IEEE International Conference on LLM-Aided Design (ICLAD)}, year={2025},
  doi={10.1109/ICLAD65226.2025.00014}}

@inproceedings{tao2024amsnet,
  title={{AMSNet}: Netlist Dataset for {AMS} Circuits},
  author={Tao, Zhuofu and Shi, Yichen and Huo, Yiru and Ye, Rui and Li, Zonghang and Huang, Li and Wu, Chen and Bai, Na and Yu, Zhiping and Lin, Ting-Jung and He, Lei},
  booktitle={IEEE LLM Aided Design Workshop (LAD)}, year={2024}, doi={10.1109/LAD62341.2024.10691781}}

@article{shi2025amsnetkg,
  title={{AMSnet-KG}: A Netlist Dataset for {LLM}-based {AMS} Circuit Auto-design Using Knowledge Graph {RAG}},
  author={Shi, Yichen and others}, journal={ACM Transactions on Design Automation of Electronic Systems},
  year={2025}, doi={10.1145/3736166}}

@misc{zhang2026amsnetq,
  title={{AMSnet-q}: Unsupervised Circuit Identification and Performance Labeling for {AMS} Circuits},
  author={Zhang, Ze and Zhou, Junzhuo and Shi, Yichen and Tao, Zhuofu and Ji, Rui and Yu, Zhiping and Chen, Quan and Lin, Ting-Jung and He, Lei},
  year={2026}, eprint={2605.01404}, archivePrefix={arXiv}}

@misc{wang2026analogretriever,
  title={{AnalogRetriever}: Learning Cross-Modal Representations for Analog Circuit Retrieval},
  author={Wang, Yihan and Li, Lei and Lai, Yao and Wang, Jing and Lu, Yan}, year={2026},
  eprint={2604.23195}, archivePrefix={arXiv}}

@misc{huang2026pcbnet,
  title={{PCBnet}: A Dataset and Automatic Construction of {SPICE} Netlists from Schematic Images},
  author={Huang, Zhen and others}, year={2026}, eprint={2608.27923}, archivePrefix={arXiv},
  note={Accepted at IEEE ICLAD 2026}}

@misc{lu2026omnisch,
  title={{OmniSch}: A Multimodal {PCB} Schematic Benchmark For Structured Diagram Visual Reasoning},
  author={Lu, Taiting and others}, year={2026}, eprint={2604.00270}, archivePrefix={arXiv}}

@misc{luo2026schgen,
  title={{SchGen}: {PCB} Schematic Generation with Semantic-Grounded Code Representations},
  author={Luo, Qinpei and Ma, Ruichun and Zhang, Xinyu and Qiu, Lili}, year={2026},
  eprint={2605.30345}, archivePrefix={arXiv}}

@misc{zou2026pcbschemagen,
  title={{PCBSchemaGen}: Reward-Guided {LLM} Code Synthesis for Printed Circuit Boards ({PCB}) Schematic Design with Structured Verification},
  author={Zou, Huanghaohe and Han, Peng and Nazerian, Emad and Zhang, Mafu and Guo, Zhicheng and Huang, Alex Q.},
  year={2026}, eprint={2602.00510}, archivePrefix={arXiv}}

@inproceedings{xu2025image2net,
  title={{Image2Net}: Datasets, Benchmark and Hybrid Framework to Convert Analog Circuit Diagrams into Netlists},
  author={Xu, Haohang and others}, booktitle={International Symposium of Electronics Design Automation (ISEDA)},
  year={2025}, doi={10.1109/ISEDA65950.2025.11100581}}

@inproceedings{huang2025netlistify,
  title={Netlistify: Transforming Circuit Schematics into Netlists with Deep Learning},
  author={Huang, Chun-Yen and Chen, Hsuan-I and Ho, Hao-Wen and Kang, Pei-Hsin and Lin, Mark Po-Hung and Liu, Wen-Hao and Ren, Haoxing},
  booktitle={ACM/IEEE Symposium on Machine Learning for CAD (MLCAD)}, year={2025},
  doi={10.1109/MLCAD65511.2025.11189145}}

@inproceedings{aldowaish2026sina,
  title={{SINA}: A Circuit Schematic Image-to-Netlist Generator Using Artificial Intelligence},
  author={Aldowaish, Saoud and others}, booktitle={Design, Automation and Test in Europe (DATE)}, year={2026},
  doi={10.23919/DATE69613.2026.11539285}}

@inproceedings{matsuo2025schemato,
  title={Schemato -- An {LLM} for Netlist-to-Schematic Conversion},
  author={Matsuo, Ryoga and others}, booktitle={ACM/IEEE Symposium on Machine Learning for CAD (MLCAD)},
  year={2025}, doi={10.1109/MLCAD65511.2025.11189059}}

@inproceedings{hsu2022automatic,
  title={Automatic Analog Schematic Diagram Generation based on Building Block Classification and Reinforcement Learning},
  author={Hsu, Hung-Yun and Lin, Mark Po-Hung}, booktitle={ACM/IEEE Workshop on Machine Learning for CAD (MLCAD)},
  year={2022}, doi={10.1109/MLCAD55463.2022.9900093}}

@misc{gulgonul2026weave,
  title={Weave: Verified Netlist-to-Schematic Conversion via Layered Graph Layout},
  author={Gulgonul, Senol}, year={2026}, eprint={2607.03835}, archivePrefix={arXiv}}

@misc{bhandari2024masalachai,
  title={{Masala-CHAI}: A Large-Scale {SPICE} Netlist Dataset for Analog Circuits by Harnessing {AI}},
  author={Bhandari, Jitendra and others}, year={2024}, eprint={2411.14299}, archivePrefix={arXiv}}

@inproceedings{thoma2021cghd,
  title={A Public Ground-Truth Dataset for Handwritten Circuit Diagram Images},
  author={Thoma, Felix and Bayer, Johannes and Li, Yakun and Dengel, Andreas},
  booktitle={Document Analysis and Recognition -- ICDAR 2021 Workshops}, series={LNCS}, year={2021},
  doi={10.1007/978-3-030-86198-8_2}}

@inproceedings{bayer2023instance,
  title={Instance Segmentation Based Graph Extraction for Handwritten Circuit Diagram Images},
  author={Bayer, Johannes and others}, booktitle={Proc. ICPRAM}, year={2023}, doi={10.5220/0011752600003411}}

@inproceedings{kunal2019align,
  title={{ALIGN}: Open-Source Analog Layout Automation from the Ground Up},
  author={Kunal, Kishor and others}, booktitle={Proceedings of the 56th Annual Design Automation Conference (DAC)},
  year={2019}, doi={10.1145/3316781.3323471}}

@article{dhar2021align,
  title={{ALIGN}: A System for Automating Analog Layout}, author={Dhar, Tonmoy and others},
  journal={IEEE Design \& Test}, year={2021}, doi={10.1109/MDAT.2020.3042177}}

@inproceedings{schinkel2007doubletail,
  title={A Double-Tail Latch-Type Voltage Sense Amplifier with 18ps Setup+Hold Time},
  author={Schinkel, Daniel and others}, booktitle={IEEE International Solid-State Circuits Conference (ISSCC)},
  year={2007}, doi={10.1109/ISSCC.2007.373420}}

@article{razavi2015strongarm,
  title={The {StrongARM} Latch [A Circuit for All Seasons]}, author={Razavi, Behzad},
  journal={IEEE Solid-State Circuits Magazine}, year={2015}, doi={10.1109/MSSC.2015.2418155}}

@article{bridgeman2002user,
  title={A User Study in Similarity Measures for Graph Drawing}, author={Bridgeman, Stina and Tamassia, Roberto},
  journal={Journal of Graph Algorithms and Applications}, volume={6}, number={3}, pages={225--254}, year={2002},
  doi={10.7155/jgaa.00053}}

@article{bridgeman2000difference,
  title={Difference Metrics for Interactive Orthogonal Graph Drawing Algorithms},
  author={Bridgeman, Stina and Tamassia, Roberto}, journal={Journal of Graph Algorithms and Applications},
  volume={4}, number={3}, pages={47--74}, year={2000}, doi={10.7155/jgaa.00025}}

@article{misue1995layout,
  title={Layout Adjustment and the Mental Map}, author={Misue, Kazuo and Eades, Peter and Lai, Wei and Sugiyama, Kozo},
  journal={Journal of Visual Languages and Computing}, volume={6}, pages={183--210}, year={1995},
  doi={10.1006/jvlc.1995.1010}}

@article{lyons1998cluster,
  title={Algorithms for Cluster Busting in Anchored Graph Drawing}, author={Lyons, Kelly A. and Meijer, Henk and Rappaport, David},
  journal={Journal of Graph Algorithms and Applications}, year={1998}, doi={10.7155/jgaa.00004}}

@inproceedings{purchase2007mentalmap,
  title={How Important Is the ``Mental Map''? -- An Empirical Investigation of a Dynamic Graph Layout Algorithm},
  author={Purchase, Helen C. and Hoggan, Eve and G{\"o}rg, Carsten}, booktitle={Graph Drawing (GD 2006)},
  series={LNCS}, volume={4372}, year={2007}, doi={10.1007/978-3-540-70904-6_19}}

@article{archambault2013map,
  title={The ``Map'' in the Mental Map: Experimental Results in Dynamic Graph Drawing},
  author={Archambault, Daniel and Purchase, Helen C.}, journal={International Journal of Human-Computer Studies},
  year={2013}, doi={10.1016/j.ijhcs.2013.08.004}}

@article{gower1975gpa,
  title={Generalized Procrustes Analysis}, author={Gower, J. C.}, journal={Psychometrika}, year={1975},
  doi={10.1007/BF02291478}}

@article{sibson1978procrustes,
  title={Studies in the Robustness of Multidimensional Scaling: Procrustes Statistics}, author={Sibson, Robin},
  journal={Journal of the Royal Statistical Society: Series B (Methodological)}, year={1978},
  doi={10.1111/j.2517-6161.1978.tb01669.x}}

@article{wang2020deepdrawing,
  title={{DeepDrawing}: A Deep Learning Approach to Graph Drawing},
  author={Wang, Yong and Jin, Zhihua and Wang, Qianwen and Cui, Weiwei and Ma, Tengfei and Qu, Huamin},
  journal={IEEE Transactions on Visualization and Computer Graphics}, volume={26}, number={1}, year={2020},
  doi={10.1109/TVCG.2019.2934798}}

@article{kruiger2017tsnet,
  title={Graph Layouts by t-{SNE}},
  author={Kruiger, J. F. and Rauber, Paulo E. and Martins, Rafael Messias and Kerren, Andreas and Kobourov, Stephen and Telea, Alexandru C.},
  journal={Computer Graphics Forum}, volume={36}, number={3}, pages={283--294}, year={2017}, doi={10.1111/cgf.13187}}

@article{gansner2013maxent,
  title={A Maxent-Stress Model for Graph Layout}, author={Gansner, Emden R. and Hu, Yifan and North, Stephen},
  journal={IEEE Transactions on Visualization and Computer Graphics}, year={2013}, doi={10.1109/TVCG.2012.299}}

@article{eades2017shape,
  title={Shape-Based Quality Metrics for Large Graph Visualization},
  author={Eades, Peter and Hong, Seok-Hee and Nguyen, An and Klein, Karsten},
  journal={Journal of Graph Algorithms and Applications}, year={2017}, doi={10.7155/jgaa.00405}}

@inproceedings{purchase1997aesthetic,
  title={Which Aesthetic Has the Greatest Effect on Human Understanding?}, author={Purchase, Helen},
  booktitle={Graph Drawing (GD 1997)}, series={LNCS}, volume={1353}, year={1997}, doi={10.1007/3-540-63938-1_67}}

@article{purchase2002metrics,
  title={Metrics for Graph Drawing Aesthetics}, author={Purchase, Helen C.},
  journal={Journal of Visual Languages and Computing}, volume={13}, number={5}, pages={501--516}, year={2002},
  doi={10.1006/jvlc.2002.0232}}

@article{ware2002cognitive,
  title={Cognitive Measurements of Graph Aesthetics}, author={Ware, Colin and Purchase, Helen and Colpoys, Linda and McGill, Matthew},
  journal={Information Visualization}, volume={1}, pages={103--110}, year={2002}, doi={10.1057/palgrave.ivs.9500013}}

@article{huang2009cognitive,
  title={Measuring Effectiveness of Graph Visualizations: A Cognitive Load Perspective},
  author={Huang, Weidong and Eades, Peter and Hong, Seok-Hee}, journal={Information Visualization}, year={2009},
  doi={10.1057/ivs.2009.10}}

@article{huang2014crossing,
  title={Larger Crossing Angles Make Graphs Easier to Read}, author={Huang, Weidong and Eades, Peter and Hong, Seok-Hee},
  journal={Journal of Visual Languages and Computing}, year={2014}, doi={10.1016/j.jvlc.2014.03.001}}

@article{purchase2012users,
  title={Graph Drawing Aesthetics---Created by Users, Not Algorithms}, author={Purchase, H. C. and Pilcher, C. and Plimmer, B.},
  journal={IEEE Transactions on Visualization and Computer Graphics}, volume={18}, number={1}, pages={81--92},
  year={2012}, doi={10.1109/TVCG.2010.269}}

@article{vanham2008perceptual,
  title={Perceptual Organization in User-Generated Graph Layouts}, author={van Ham, Frank and Rogowitz, Bernice},
  journal={IEEE Transactions on Visualization and Computer Graphics}, volume={14}, number={6}, pages={1333--1339},
  year={2008}, doi={10.1109/TVCG.2008.155}}

@article{dwyer2009comparison,
  title={A Comparison of User-Generated and Automatic Graph Layouts}, author={Dwyer, Tim and others},
  journal={IEEE Transactions on Visualization and Computer Graphics}, volume={15}, number={6}, pages={961--968},
  year={2009}, doi={10.1109/TVCG.2009.109}}

@article{kieffer2016hola,
  title={{HOLA}: Human-like Orthogonal Network Layout}, author={Kieffer, Steve and Dwyer, Tim and Marriott, Kim and Wybrow, Michael},
  journal={IEEE Transactions on Visualization and Computer Graphics}, volume={22}, number={1}, pages={349--358},
  year={2016}, doi={10.1109/TVCG.2015.2467451}}

@inproceedings{mooney2024landscape,
  title={The Multi-Dimensional Landscape of Graph Drawing Metrics},
  author={Mooney, Gavin J. and Purchase, Helen C. and Wybrow, Michael and Kobourov, Stephen G.},
  booktitle={IEEE Pacific Visualization Conference (PacificVis)}, year={2024}, doi={10.1109/PacificVis60374.2024.00022}}

@article{welch2017symmetry,
  title={Measuring Symmetry in Drawings of Graphs}, author={Welch, E. and Kobourov, S.},
  journal={Computer Graphics Forum}, volume={36}, number={3}, pages={341--351}, year={2017}, doi={10.1111/cgf.13192}}

@inproceedings{klammler2018aesthetic,
  title={Aesthetic Discrimination of Graph Layouts}, author={Klammler, Moritz and others},
  booktitle={Graph Drawing and Network Visualization (GD 2018)}, series={LNCS}, year={2018},
  doi={10.1007/978-3-030-04414-5_12}}

@article{haleem2019readability,
  title={Evaluating the Readability of Force Directed Graph Layouts: A Deep Learning Approach},
  author={Haleem, Hammad and others}, journal={IEEE Computer Graphics and Applications}, year={2019},
  doi={10.1109/MCG.2018.2881501}}

@misc{domros2024modelorder,
  title={Diagram Control and Model Order for {Sugiyama} Layouts}, author={Domr{\"o}s, S{\"o}ren and von Hanxleden, Reinhard},
  year={2024}, eprint={2406.11393}, archivePrefix={arXiv}, note={Diagrams 2024}}

@article{dibartolomeo2026aesthetics,
  title={Do Graph Drawing Aesthetics Matter for {AI}? A Replication of Foundational Studies in Graph Readability},
  author={Di Bartolomeo, Sara and others}, journal={Computer Graphics Forum}, year={2026}, doi={10.1111/cgf.70436}}

@article{didimo2026gd4llm,
  title={{GD4LLM}: How Layout Quality and Prompting Influence {LLM} Understanding of Graph Drawings},
  author={Didimo, Walter and Montecchiani, Fabrizio and Piselli, Tommaso},
  journal={IEEE Transactions on Visualization and Computer Graphics}, year={2026}, doi={10.1109/TVCG.2026.3677884}}

@article{miller2026mllm,
  title={Exploring {MLLMs} Perception of Network Visualization Principles}, author={Miller, Jacob and others},
  journal={IEEE Transactions on Visualization and Computer Graphics}, year={2026}, doi={10.1109/TVCG.2026.3681983}}

@misc{zhang2026beauty,
  title={Beauty in the Eye of {AI}: Aligning {LLMs} and Vision Models with Human Aesthetics in Network Visualization},
  author={Zhang, Peng and Li, Xuefeng and Wang, Xiaoqi and Shen, Han-Wei and Hu, Yifan}, year={2026},
  eprint={2604.03417}, archivePrefix={arXiv}}

@inproceedings{chen2024mllmjudge,
  title={{MLLM}-as-a-Judge: Assessing Multimodal {LLM}-as-a-Judge with Vision-Language Benchmark},
  author={Chen, Dongping and others}, booktitle={Proceedings of the 41st International Conference on Machine Learning (ICML)},
  series={PMLR}, volume={235}, pages={6562--6595}, year={2024}}

@inproceedings{wang2024fair,
  title={Large Language Models are not Fair Evaluators}, author={Wang, Peiyi and others},
  booktitle={Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (ACL)},
  pages={9440--9450}, year={2024}, doi={10.18653/v1/2024.acl-long.511}}

@inproceedings{zheng2023judging,
  title={Judging {LLM}-as-a-Judge with {MT-Bench} and {Chatbot Arena}}, author={Zheng, Lianmin and others},
  booktitle={Advances in Neural Information Processing Systems 36 (NeurIPS)}, year={2023}}

@inproceedings{laskar2025judging,
  title={Judging the Judges: Can Large Vision-Language Models Fairly Evaluate Chart Comprehension and Reasoning?},
  author={Laskar, Md Tahmid Rahman and others}, booktitle={Proceedings of ACL 2025 (Industry Track)}, year={2025},
  doi={10.18653/v1/2025.acl-industry.83}}

@inproceedings{patil2020read,
  title={{READ}: Recursive Autoencoders for Document Layout Generation}, author={Patil, Akshay Gadi and others},
  booktitle={IEEE/CVF CVPR Workshops}, year={2020}, doi={10.1109/CVPRW50498.2020.00280}}

@inproceedings{kikuchi2021constrained,
  title={Constrained Graphic Layout Generation via Latent Optimization}, author={Kikuchi, Kotaro and others},
  booktitle={Proceedings of the 29th ACM International Conference on Multimedia}, year={2021},
  doi={10.1145/3474085.3475497}}

@article{kendall1945ties,
  title={The Treatment of Ties in Ranking Problems}, author={Kendall, M. G.}, journal={Biometrika}, volume={33},
  number={3}, pages={239--251}, year={1945}, doi={10.1093/biomet/33.3.239}}

@article{hubert1985comparing,
  title={Comparing Partitions}, author={Hubert, Lawrence and Arabie, Phipps}, journal={Journal of Classification},
  year={1985}, doi={10.1007/BF01908075}}

@article{bradley1952rank,
  title={Rank Analysis of Incomplete Block Designs: {I}. The Method of Paired Comparisons},
  author={Bradley, Ralph Allan and Terry, Milton E.}, journal={Biometrika}, year={1952}, doi={10.2307/2334029}}

@book{horowitz1989art,
  title={The Art of Electronics}, author={Horowitz, Paul and Hill, Winfield}, edition={2nd},
  publisher={Cambridge University Press}, year={1989}, note={Appendix E: How to Draw Schematic Diagrams}}

@misc{iec61082,
  title={{IEC} 61082-1:2014 Preparation of documents used in electrotechnology -- Part 1: Rules},
  author={{International Electrotechnical Commission}}, year={2014}}

@misc{ipc2612,
  title={{IPC-2612}: Sectional Requirements for Electronic Diagramming Documentation (Schematic and Logic Descriptions)},
  author={{IPC}}, year={2010}}
```
