# ANCHOR positioning for DAC 2027 (round 4)

Sources: the four survey notes here, `../PLAN.md`, `../LOG.md`, `../understand/SYNTHESIS.md` (2026-10-18).
Tags: **[V]** venue verified; **[A]** arXiv verified, venue only from the arXiv comment or unpublished; **[U]** unverified.

## 1. Related-work map

| Work | Venue/year | Task | Correctness guarantee | Compared with a human reference? | LLM role | Code |
|---|---|---|---|---|---|---|
| **ANCHOR** | DAC'27 submission | SPICE netlist → editable draw.io / xschem; Virtuoso adapter offline only | Saved file re-read and certified for connectivity **and parameters**; native LVS only on 2 toy decks so far | Round 4: ALIGN-Ref (9 circuits, relational metrics) | Discrete arrangement plan compiled into CP-SAT constraints | Private repo |
| Schemato | MLCAD'25 [V] | netlist → LTspice `.asc` | Compile rate; GED score (no guarantee) | **Yes**: pixel MSSIM and BLEU against the original `.asc` (117 circuits) | Fine-tuned generator (Llama-3.1-8B) | No |
| EEschematic | ISCAS'26 [V] | SPICE → schematic | None (LLM repair prompts) | No; authors rated 3 circuits | MLLM writes coordinates | MIT (prompts) |
| Weave | arXiv'26 [A] | netlist → LTspice `.asc` | Round-trip net-partition check with a safe-mode fallback; repo adds an LTspice re-netlist | No ("does not yet report" visual metrics) | None (elkjs) | Yes |
| Hsu & Lin | MLCAD'22 [V] | analog netlist → EDIF | Not reported | No; compared with 2 commercial tools | None (PPO placement) | No (patent) |
| AEM-PCB Reverser; Yang et al. | TCAD'24 [V]; Discover AI'26 [V] | PCB netlist → schematic (RL / GNN) | Not reported | Claims human-comparable; method [U] | None | No |
| Classical: Arya; Stok & Koster; Lee & McNamee; SPAR | DAC'85, DAC'89, ICCAD'89/'92, TCAD'93 [V] | Rule-based generation | By construction | No quantitative comparison | None | No |
| asg; Lcapy | WOSET'20; PeerJ CS'22 [V] | Gate-level SPICE → Xschem/KiCad; netlist plus hints → CircuiTikZ | By construction | No | None | MIT; open |
| SchGen | arXiv'26 [A] | Text → KiCad (PCB) | Execution + ERC; netlist Jaccard against source | No (source layouts exist but unused) | Code with relative offsets | MIT |
| PCBSchemaGen | arXiv'26 [A] | Text → SKiDL → KiCad | Frozen 5-layer verifier (κ=0.91 vs engineer) | No; no placement | Code synthesis + bandit refinement | MIT |
| CircuitLM | ICLAD'26 [A] | Natural language → CircuitJSON | ERC + LLM meta-judge | No (expert audit, no coefficient) | 5 agents | MIT |
| MultModLM | arXiv'26 [A] | RTL → schematic image | None | No, by design; LLM-vs-human κ≈0 | LLM draws the image | No |
| AnalogCoder / -Pro | AAAI'25 / TCAD'26 [V] | Spec → SPICE netlist (no drawing) | Simulation checks | n/a | Generator + verified subcircuit library | Yes |
| LLM-SPICEMixer | MLCAD'26 [A] | GA netlist search | SPICE reward | n/a | LLM as a GA operator (+8.4%, p=0.005) | — |
| Readers: Image2Net, Netlistify, SINA, AMSnet 2.0, Masala-CHAI | ISEDA'25, MLCAD'25, DATE'26, ICLAD'25 [V]; Masala-CHAI [A] | Image → netlist | Netlist F1 / GED | They supply ground truth | Varies | Partly |
| HOLA | TVCG'16 [V] | Graph layout | n/a | **Yes**: blinded ranking against the best human layout (HOLA 1.80 vs human 1.75) | None | — |

**Gap:** no work measures placement-level agreement with a designer's drawing (relative positions, symmetry axes, grouping, port sides, wire-vs-label choice); Schemato's is pixel-level.

## 2. Where ANCHOR is stronger and where it is not

**Stronger, if round 4 closes the open items**
- **Verification of the saved deliverable.** Weave already does a round-trip connectivity check, so "first to verify" is false. The real differences are that ANCHOR's certificate covers **device parameters**, works at transistor level with hierarchy, and gates the search. It is not yet *independent*: it shares the parser, stencils and rail rules with the generator. Independence needs native xschem + Netgen LVS on every saved ALIGN output plus a mutation-based false-accept bound. Among analog LLM generators, none re-parses its saved file.
- **Conventions as solver constraints.** Exact CP-SAT placement with hard pairs and mirror axes beats LLM-written coordinates (EEschematic) and is verifiable. Hsu & Lin is the closest prior work, but there the conventions are only an RL reward term.
- **A reference-based evaluation.** The niche is open. Round-2 LTspice order agreement (not chance-corrected): ANCHOR 0.595, Weave 0.468, rules-BoN 0.603.

**Weaker or not novel**
- **Native EDA output is not a differentiator.** The main deliverable is draw.io. xschem has been checked on two toy decks, and the Virtuoso path has no PDK. Weave (LTspice, 3,460 ADI files), asg (Xschem), SchGen (KiCad) and Schemato already emit native formats. Claim xschem only after the native LVS run, and drop the Virtuoso claim.
- **The LLM role has a null result:** 19/24 J ties, 11/24 byte-identical pairs. "LLM inside a verified search" is not new (LLM-Modulo, LLM-SPICEMixer, PCBSchemaGen).
- **The structure rules are wrong in places:** rails wrong in 4/12 prompts, false SC pairs, `vout` drawn as a supply. Those are functional errors the certificate cannot see. Convention score C is circular.
- **Small, already-seen data:** 9 references; every ALIGN circuit was used in R1–R3; no human study.

## 3. What to adopt for round 4, and what to skip

| Idea | Adopt (adapted to ALIGN only) | Skip (evidence) |
|---|---|---|
| Knowledge injection | Deterministic structure first: rails, clocks, pairs and stages, with the LLM's corrections checked by topology tests (TopoSizing; AnalogXpert 7→40%). Task-matched motif→arrangement exemplars taken only from non-ALIGN sources (Analog Design Bench [A]: +18.7 pp). Recognizer code the LLM writes once and caches (GENIE-ASI, MLCAD'25 [V]). | Generic analog-style skill documents (little benefit, sometimes harmful). RAG over papers (no ablation anywhere). Fine-tuning (fails under shift, per ATLAS; out of scope). |
| Reviewer/critic loop | A deterministic critic writes localized violations (pairs, axis, port side, label conflicts, bends). The LLM proposes edits. An edit is accepted only if it is certified and Pareto-improves a reference-free designer objective, and the best state is kept (LLM-Modulo [V]; Stechly ICLR'25 [V]). Controls: a verdict-only re-prompt, random legal edits with the same number of attempts, and K resamples without feedback. | Persona debate (no better than voting at equal compute; Choi NeurIPS'25 [V]). Using one model as both generator and judge (self-preference; Panickssery NeurIPS'24 [V]). Letting a VLM score, accept edits or count crossings (MultModLM κ≈0). |
| Reference-based metrics | Bind devices by netlist isomorphism over the automorphism orbit. Per-axis τ-b, orthogonal order, kNN-within, mirror-pair F1, port side, label-net F1. Report each with a content-free null and an inter-drawer ceiling. Validate with a metamorphic degradation ladder. Freeze annotations by sha256 before scoring. | Pixel MSSIM, BLEU and Hausdorff as primary metrics. Cluster ARI below 10 devices (Bridgeman & Tamassia JGAA'02 [V]). Feeding any ALIGN-Ref content into the loop. |
| Experience library | Verified motif→arrangement templates keyed by subgraph isomorphism, admitted only if verified and improving, evaluated leave-one-circuit-out (MechMem-RTL [A]: 180 vs 107 for similarity RAG). With 12 circuits, report it as a feasibility result, not a headline. | Free-text "lessons" memory; retrieval by similarity. |

**Expectation:** with matched budgets and strong baselines, LLM gains shrink to 0–10% (AutoSizer, PPSN'24); any LLM value will appear in designer fidelity, which J ignores, not in J.

## 4. Three candidate contribution statements (each defensible with ALIGN only)

1. **Designer-referenced evaluation.** *"We give the first placement-level, designer-referenced evaluation of transistor-level netlist-to-schematic generation: frozen, double-annotated references for 9 ALIGN circuits and a relational fidelity score with chance and ceiling normalization. We show that crossing and label objectives, including our own, do not track designer fidelity."*
   Evidence: E1 (no generation) plus the metamorphic ladder on DEV. It holds whatever E4 shows.
2. **Why the LLM did not help, and where it does.** *"In solver-based schematic generators, LLM guidance is invisible because the LLM's action space lies inside the search space and the objective cannot see its decisions. When the LLM is redirected to decisions the solver cannot make (structure corrections, port sides, label nets, stage arrangement) and these are compiled into constraints, designer fidelity rises over matched rule-only and random-plan arms at equal solver budget, with 100% certified outputs."*
   Evidence: E2 (enumeration plus a random-valid-plan arm) and E4 arms (ii)/(iii)/(vi), 3 seeds, paired tests. If E4 is null, the claim becomes a controlled negative result that is still supported by E2.
3. **Measured residual risk.** *"Every saved schematic is certified against the source netlist for connectivity and parameters, cross-checked by an independent toolchain (xschem + Netgen, with attributes read from the drawing), and a mutation study bounds the false-accept rate (Clopper–Pearson). No prior netlist-to-schematic work reports this measurement."*
   Evidence: E5 on all 39 decks and all E4 outputs.

## 5. Must-cite papers and likely reviewer objections

**Must cite**
- Competitors and lineage: Schemato, EEschematic, Weave [A], Hsu & Lin, AEM-PCB Reverser, the FITEE'25 review, Arya DAC'85, Stok & Koster DAC'89, Lee & McNamee ICCAD'92, SPAR, asg, Lcapy, ELK (Schulze JVLC'14).
- Data: ALIGN (Kunal DAC'19; Dhar D&T'21), AnalogGenie ICLR'25, SGAnalog [A, workshop], AMSnet 2.0 (data release [U]), Image2Net, Masala-CHAI [A].
- LLM with a verifier: LLM-Modulo, Huang ICLR'24, Stechly ICLR'25, PCBSchemaGen [A], LLM-SPICEMixer [A], AnalogCoder/-Pro, MultModLM [A], MechMem-RTL [A], GANA ICCAD'20, GENIE-ASI.
- Metrics: Bridgeman & Tamassia, Misue'95, HOLA.

**Do not cite** without checking first: TOPCELL "DAC'26" [U], "PCBgen DAC'26" (not found), the venues of Voyager, Large Language Monkeys and Stroebl [U], the FunSearch author list (incomplete), and AEM-PCB's human-comparison method [U].

**Likely objections and responses**
1. *"Schemato already compares with human drawings; Weave already verifies."* Ours is relational and placement-level, with null and ceiling; the certificate is parameter-exact, with independent LVS and a measured false-accept bound.
2. *"Nine author-annotated references on development-exposed circuits."* Two annotators plus adjudicator, frozen hashes, per-circuit results, framed as a pilot; scale-up via AnalogGenie Cadence/Book pairs and SGAnalog.
3. *"ALIGN figures are publication illustrations with mismatched names."* Bind by isomorphism, not name; re-check the double-tail MLOAD swap; add the 2019 Virtuoso screenshots as second references.
4. *"Fidelity is not readability."* Claim fidelity only. Optionally run a small blinded ranking with designers (HOLA protocol). No VLM judge is used as evidence.
5. *"Gains come from budget."* Matched-budget and 2× controls, random-plan and LLM-only arms; report calls and tokens.
6. *"One model family, few seeds."* Acknowledge; ≥3 seeds; scoped claims.
7. *"The verifier shares code with the generator"; "electrically exact but functionally wrong."* Independent LVS; report electrical and functional correctness separately, with gold role checks.
8. *"Leakage."* No ALIGN-Ref content in any knowledge source or objective; an anonymized-names arm (H4).
9. *"Virtuoso/PDK claims."* Call it a prototype or drop it.
