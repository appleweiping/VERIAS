# LLM-side improvement spec: why Claude's arrangement differs from the official drawing, and what to change

Scope: the 90 dev_confirm90 pairs (dev only). Baseline: LLM-direct, round-7 house rules, no brief, exemplars or prior. Mean DF-X 0.631, recomputed from the records with a maximum difference of 0.0. No model calls were made. Every number is from an offline re-scoring or from runs already recorded.

**Evidence tags**
- **[C]** confirmed by the verifier.
- **[P]** partly confirmed.
- **[L]** lens-only and unverified. Not used to rank anything.
- **[D]** measured live in the DEV_LOG pilot of 2026-11-18 (probe30, code 7a431180).
- **[M]** recomputed for this spec from run records or lens outputs. Scripts are in <session scratch>/llmdiag/spec/.
- **[code]** read from the source.

---

## 1. Diagnosis

### 1.1 How big the gap really is
- **Headroom to the oracle.** Claude reaches 0.631 and oracle_pin 0.940, a gap of 0.309. That 0.94 cannot be reached. Two transcriptions of the same figure agree only at DF-X 0.785 (n=31, AnalogGenie only) [C]. Against that ceiling the realistic headroom is about 0.15, and about 0.21 on AnalogGenie, where Claude scores 0.574 (n=42) [M].
- **The engine is not the bottleneck.** Re-realising Claude's own draft pinned gives 0.640 (claude_pin). That is +0.009 [+0.002, +0.016] over the raw draft, with 33 wins, 46 ties and 11 losses [C]. Category (a) is solved.
- **Which part of the plan holds the loss** (n=90, gain over claude_pin; the three do not add up) [C]:
  - slots (official rows, columns and positions): +0.210;
  - orientation: +0.050;
  - label nets and port sides: +0.033.
- **Caveat on slots.** 4 of the 8 DF-X terms depend only on positions, so slots dominating is partly built into the metric.

### 1.2 Where the slot and orientation loss sits

| part of the arrangement | gain if set to official | n | tag |
|---|---|---|---|
| Every recognised structure: positions and orientation | +0.040 over 90 (+0.056 on the 65 pairs with structures) | 90 | [C] |
| — positions only | +0.010 | 90 | [C] |
| — orientation only | +0.032 | 90 | [C] |
| Random device groups of the same sizes (control) | +0.009 | 90 | [C] |
| Gate side of every transistor | +0.040 [0.030, 0.051]; complex +0.069 | 90 | [C] |
| Block centroids moved to official, Claude's drawing kept inside each block | +0.071 on 31 multi-block pairs (+0.025 over 90); random-partition control −0.046 | 31 | [P] |
| Rails exactly as official | +0.017 | 90 | [C] |
| Supply only as official | +0.006 | 90 | [C] |
| Internal-net labels removed | +0.004 | 90 | [C] |

What this means:
- Inside recognised structures Claude already follows the positional conventions (pairs level, tails on the rail side, loads on the drain side, PMOS above NMOS, stack order).
- The structure convention it breaks is **mirroring**. Of the 297 close pairs the official draws mirrored, Claude breaks 127, and 117 of those are in the same row with both gates on the same side [C].
- The rest of the slot loss lies between blocks [P] and among devices in no recognised structure. That second share was not measured in isolation.

### 1.3 By cause

| cause | finding | numbers | tag |
|---|---|---|---|
| **Guidance: missing or wrong** | Symmetric neighbours not mirrored. No global rule works: "gate faces net" −0.001, "all gates left" −0.067. | Official gate on the right 421/991, Claude 284/991. A reference-free pairwise rule on Claude's own drawing gives +0.0086 [0.003, 0.015] (complex +0.021). | [C] |
| | Block composition. The official stacks blocks vertically in 13/31 multi-block pairs; Claude lays 9 of those 13 out horizontally. For ≥3 blocks the x order between blocks is near random (0.06, n=13). | ceiling +0.025 / 90 | [P] |
| | Complex drafts are strips: median aspect 2.68 vs 1.70. Within complex, wide drafts score 0.474 vs 0.578 (association only). | | [P] |
| | H6.5 contradicts its own figure: it asks for local supply symbols while supply is drawn in pieces in only 28%. Supply as label net: Claude 63/73, official 26/70. | +0.006 (supply as official) | [C] |
| | H2.1 applied to clocked pass switches: official horizontal 16/22, Claude 0/22. Only 7 pairs, all AnalogGenie. | ≈ +0.002 | [C] |
| | No side rule for gate-only bias and control ports. No proposed side exceeds 48% in its class. | +0.004–0.006, untested | [P] |
| | Relations where the hold-out prior is confident and Claude disagrees (p ≥ 0.85). The prior is right in 85% on x (n=211) and 76% on y (n=420). | about +0.01, regression extrapolation | [P] |
| | "Bias left" defaults (H1.3, H4.2). Bandgap core-left is AnalogGenie style only (analogretriever median x 0.55). | ~0 | [P] |
| **Guidance given but not followed** (needs feedback, not more text) | Label-only grids: 4 power drafts with 30–43 devices, every device isolated (official maximum 6%). Grid DF-X 0.448 vs 0.501 for other complex power drafts. | | [C] |
| | Internal-net labels on complex circuits: 45.5 per pair vs 10.1 official. | +0.004 | [C] |
| **Understanding (brief)** | Brief over-reports cascodes on branching nodes: stacked 41% (31/76) vs 73% (32/44) on series nodes. Claude already matches both rates. | ~0 | [C] |
| | High-confidence mirrors are mostly bias distribution: one row 12/20; two-device ones mirrored 6/13. | +0.002 | [C] |
| | Brief covers only 26% of the DF-X mirror pairs. A brief-free checker already gets most of the gain. | ≤ +0.003 beyond the checker | [P] |
| | Feedback detection needs a depth gap ≥ 2 (brief.py:862), so Miller and feedback passives at gap 1 are never flagged. | ≤ +0.003 | [P] |
| | K coupling is not parsed: 4 decks have K lines, evidence from 1 pair. | | [P] |
| | No switching-converter or power-train hypothesis in brief.hypotheses. | 3 pairs | [P] |
| **Selection and feedback** | LLM-direct delivers the first passing version; 66/90 never showed a picture. | | [C] |
| | In the method, look→fix changes nothing: DF-X −0.002, and its operations are only text and label moves. | | [D] |
| | Selection picks A in 24/30 pairs; regret 0.018. | | [D] |
| | drawcheck has no arrangement finding at all; its codes cover only overlap, collision and wire geometry. | | [code] |
| | An LLM-free copy of a close exemplar beats claude_pin. | +0.030, 5-fold CV | [C] |
| **Reference noise and style** | Twin-transcription agreement: port_side 0.878, label_f1 0.472, DF-X 0.785. | | [C] |
| | The exemplar gain is mostly AnalogGenie→AnalogGenie, and source is fully confounded with type. | | [P] |
| **Metric** | A 4-pin switch symbol (Claude) against a 2-pin reference switch gives an empty orientation descriptor. | +0.0025 over 90; switched_capacitor 0.463 → 0.522 | [C] |
| | An empty reference label set scores F1 = 0 (10 pairs). | +0.010 if treated as undefined | [C] |
| | One mirror decision counts in both orient_inv and pair_recall. | | [C] |
| **Engine** (affects B only) | `_pin_intent` drops rotated transistors. | | [C] |
| | The LLM-direct block symbol puts pins in .subckt order. Affects the baseline only; the engine has role-sided blocks. | | [P] |

**What the pilot already showed** [D, M]:
- Context alone (brief + 90 prior hint lines + 3 exemplars) gave draft_only +0.019 [−0.014, 0.053] over LLM-direct.
- Per term, only port_side moved clearly: +0.073 [+0.015, +0.135], 9 wins / 4 losses [M].
- pair_recall +0.077 (n=23) and row_ari −0.049 are not significant [M].
- So Claude uses some of the context but not for slots. The findings it is shown say nothing about the arrangement.
- **Presentation limits** [code]:
  - Exemplar grids are cut at 30 devices, analogous pairs at 12 and port sides at 14 (topo_sim._grid_text / exemplar_text).
  - Exemplars are shown at any similarity (`exemplars(min_sim=0.0)`).
  - The hints list the prior's orientation, label and port decisions first. Those are worse than Claude's own (port side 0.52 vs 0.63 on 256 ports [P]).
  - 9 of the 41 close-exemplar pairs, and 18 of all 90 queries, have more than 30 devices [M].

### 1.4 By type and tier
Mean DF-X per tier and per type is from llm_direct.jsonl [M]. The tier means differ from the brief: medium is 0.674 (not 0.65) and comparator 0.588 (not 0.48).

| group | n | DF-X | main causes | best lever |
|---|---|---|---|---|
| simple | 30 | 0.690 | single archetypes mostly right; small label sets swing F1 | metric (R0) |
| medium | 30 | 0.674 | — | R1, R2 |
| complex | 30 | 0.529 | orientation (+0.069 [C]), strips [P], internal labels [C], block order [P] | R1, R2, R3 |
| **power × complex** | 13 | **0.485** (20% of all loss) | 4 label grids [C]; 75 of the 127 mirror breaks fall in 5 complex power drafts [P]; power train not the main path [P] | R1: 12 of 13 have an exemplar at sim ≥ 0.6, and the gated copy gives 0.491 → 0.545 [M]; R3; R2 |
| reference_bias | 9 | 0.623 | block order core vs bias (AnalogGenie style) [P] | R1: medium 0.614 → 0.752, n=5 [M] |
| data_converter | 5 | 0.559 | pass switches vertical [C]; simple pair 0.377 (ag-3036/3030) | R1: simple 0.377 → 0.786, n=2 [M]; H2.1 exception |
| comparator | 8 | 0.588 | latch axis and latch as a routed row (visual, 2–3 examples [P]); 2/8 have an exemplar at sim ≥ 0.55 | R2; R9 (measure first) |
| switched_capacitor | 3 | 0.463 | metric artefact (→ 0.522 [C]); no close exemplar | R0 |
| rf | 4 | 0.601 | K coupling (1 pair) [P]; no close exemplar | brief K fact (R8) |
| amplifier | 14 | 0.677 | label_f1 0.31, of which 6 pairs are empty reference sets [C] | R0; copying hurts simple amplifiers (0.756 → 0.684, n=6 [M]) |
| oscillator, current_mirror, logic, filter, small_signal, other | 3–8 each | 0.667–0.743 | single archetypes, close to official | none; never force a copy |

By source [M]: analoggenie 0.574 (n=42), image2net 0.601 (17), analogretriever 0.705 (23), amsnet 0.765 (4).

---

## 2. Ranked changes

**Detection limits.** The pilot's paired CI half-width is about 0.034 on probe30, and about 0.02 on confirm90 (scaled by √3, an assumption). Single changes worth +0.002 to +0.01 cannot be seen in DF-X on probe30. So:
- Measure LLM-free changes offline on all 90 pairs.
- Measure live changes by a **mechanism metric** (did Claude do it?) on probe30, and by DF-X on confirm90 as a bundle.

### R0 (prerequisite, not an LLM change): remove the two confirmed metric artefacts before any comparison
- **Change:**
  - `src/n2s/fidelity.py` orientation_descriptor: ignore a switch's control pins (cp, cn) so 4-pin and 2-pin switches compare.
  - label_f1: treat an empty reference label set as undefined.
  - Apply to every arm, report DF-X both ways, and pre-register it next to refine-logs/SELECTION.md.
- **Evidence** [C]:
  - Switch artefact: +0.0025 over 90; switched_capacitor 0.463 → 0.522.
  - Empty sets: +0.010; 10/85 pairs.
- **Do not** also drop rails from label_f1: that change goes the other way (−0.007) [C].
- **Measure:** re-score existing records; no run needed.
- **Risk:** changing a frozen metric. Keep the old DF-X as a column. The twin ceiling must be recomputed too.

### R1: exemplar-transfer candidate C, made without a model call, gated by similarity
- **Change:**
  - Port the context lens's matcher and transfer into src/n2s/topo_sim.py (or a new src/n2s/transfer.py). Sources: `.../llmdiag/context/matcher.py`, `transfer.py`.
  - In `drivers.run_draft`, when the top exemplar has sim1 ≥ 0.6 and coverage ≥ 0.5:
    - build `plan_from_drawing(exemplar_official, exemplar_circuit, pin=True)`;
    - re-key it to the query's device names;
    - fill unmatched devices with pinplace;
    - realise it with `engine7.realize_plan` as candidate C, next to A (the draft) and B (the draft pinned).
  - Selection rule, reference-free: when C exists and passes the gate, prefer C. Otherwise use the learned A/B choice. Also report the learned score over A, B and C.
- **Evidence** [C]:
  - Gated rule 0.674 vs claude_pin 0.640. Leave-one-out threshold 0.674; 5-fold CV gain +0.030 (range +0.015 to +0.034).
  - At sim ≥ 0.6 (n=41): +0.075 [+0.022, +0.134], 22 wins / 18 losses. The copy is better on every term.
  - The copy loses in 42/44 pairs below sim 0.55.
- **Expected effect:**
  - About +0.03 over 90, mostly power, reference_bias and data_converter (AnalogGenie).
  - On probe30 only +0.013 (0.643 vs 0.630; 21 close pairs) [M], so measure on all 90.
- **Measure:**
  - Offline first, at no model cost: claude_pin vs gated C on the 90 LLM-direct drafts.
  - Then on the pilot's candidate sets (runs/r7/dev/llm_draft_loop): llm_draft vs llm_draft + C, with o2 regret of the learned selection.
  - Report per source dataset and per type. Also measure C's readability offline (crossings, bends, util from drawcheck); B-type candidates were less readable in the pilot (bends 14.2 vs 10.1) [D].
  - Live: none needed for C itself.
- **Risk:**
  - Teaches the AnalogGenie Gallery style (sim ≥ 0.6: AnalogGenie 0.666 vs 0.544; analogretriever gain smaller) [P].
  - The threshold was tuned on dev90; confirm it on val before test.
  - C is not Claude's work. Report an LLM-free "C only" arm, so the paper does not credit Claude with C's gain.

### R2: mirror symmetric neighbours (pairwise rule, used in three places)
- **Change.** One reference-free function, `sym_neighbours(drawing, circuit)`. It finds same-kind transistors that are adjacent in one row and relates them by what they share. It is used in three places:
  - (a) as a mechanical post-pass producing B′: the B plan with `orient` set per pair;
  - (b) as a look→fix finding (R3);
  - (c) as a new house rule in house_rules.md after H3.6.

  Proposed rule text:
  > - H3.7 Mirror symmetric neighbours. Two transistors of the same kind that stand side by side in one row and are symmetric in the circuit are drawn as mirror images, never both with the gate on the same side. Which way they face follows what they share: a common gate net (a mirror, two devices on one bias line) - gates face each other ({{pct:rates.sym_inward@shared_gate}}); a common non-rail source or drain net (a differential pair, two devices on one output node) - gates face outward ({{pct:rates.sym_outward@shared_channel}}). Two devices that share only a rail have no preferred facing: decide by where their gate nets go (H2.2).

  Add these keys to scripts/r7/learn_conventions.py and measure them dev-wide. The dev90 values are:
  - inward 130/180 (72%) when gate and channel are shared, 40/66 (61%) gate only;
  - outward 112/162 (69%) for a shared non-rail channel;
  - only 39% (56/145) outward for rail-only pairs, hence no rule there [C].
- **Evidence:**
  - Official gate sides would give +0.040 (49 wins / 0 losses) [C].
  - The rule applied to Claude's own same-row neighbours: +0.0086 [0.003, 0.015], complex +0.021; +0.0073 without rail-only pairs [C].
  - The four grids give 17% of the oracle gain [C].
- **Expected effect:** +0.007 to +0.009 for B′ (mechanical). For A, whatever share of findings Claude acts on.
- **Measure:**
  - Offline: B vs B′ on all 90 LLM-direct drafts and on the probe30 pilot drafts.
  - Live mechanism: the share of flagged pairs that are mirrored after look→fix. Compare llm_draft vs llm_draft_loop against the matched control draft_random_fix.
- **Risk:**
  - DF-X counts each mirror decision twice, so the gain is partly metric.
  - The rule is wrong in about 30% of flagged cases. Keep it a finding Claude may overrule with a stated reason; never make it a gate.

### R3: an arrangement checker that feeds look→fix and, for one finding, the gate
- **Why:** look→fix as built is presentation polish [D]. The findings Claude receives contain no arrangement item [code].
- **Change:** a new module `src/n2s/studio/arrangecheck.py` (reference-free; reads the version and the circuit). Its findings are added to the `show` text. Message templates:
  - `mirror_same_side` (R2): "M3 and M4 share gate net NB and source net VSS and stand side by side in row 2, both gates left; designers draw such a pair as mirror images with the gates facing each other (72% of dev cases): flip M4 (orient M4 gate R)."
  - `label_only_device`: "14 of 37 devices (X5, M12, ...) reach every other device only through net labels; draw their signal nets as wires (H6.4)." Make it **gate-eligible** when the isolated share is > 0.5: official drawings reach at most 6%, the grids 100% [C]. A ">30% of non-rail nets by label" flag would fire on 22 official drawings, so do not use it [C].
  - `prior_conflict`: only relations with hold-out prior p ≥ 0.85 that the drawing breaks (median 6 y-items in 51 circuits, 3 x-items in 35 [P]). Example: "M7 is drawn below M3; the layout prior puts it above (p = 0.93: <the prior's rationale>)."
  - `strip`: aspect above the dev p90 strip ratio for the drawing's size class. Example: "the drawing is 3.1 times as wide as tall (dev drawings: median 1.7): fold the later stages into a second band below the first." [P, association only]

  LOOK_REQUEST in prompts.py: insert before "# Your task":
  > # Arrangement checks
  > {arrangement}
  > These compare your arrangement with how designers draw such circuits (measured on official dev drawings). They are not errors in the file; each marks a place where the drawing departs from the usual convention. Fix them first, with plan operations (orient, mirror_pair, relate, order_groups) or editor operations (flip, move), unless the circuit gives a reason to keep your choice; give that reason in "notes". Presentation problems (text collisions, overlaps) come after.

  House rule H6.4: append "A drawing in which more than half of the devices reach the others only through labels fails the gate."
- **Evidence:** the pieces are [C] (mirror rule, grids) and [P] (prior conflicts, strips). Whether Claude acts on findings is unmeasured.
- **Expected effect:**
  - The 4 grids must become real schematics. DF-X about +0.002 over 90 [C], but it moves 4 unacceptable drawings.
  - Prior conflicts about +0.01 if followed [P].
  - Mirror items up to the B′ gain for A.
- **Measure:**
  - llm_draft vs llm_draft_loop with the findings, against draft_random_fix.
  - Mechanism: findings resolved per kind, isolated-device share, aspect.
  - Cost: calls per pair (pilot 2.37 with the loop; cap MAX_MODEL_CALLS = 5).
  - The new gate applies to LLM-direct as well. Re-run its 4 grid pairs and watch deliverability.
- **Risk:**
  - More operations mean more cost and more broken versions; a forced re-wiring of 30–43-device grids may fail the gate.
  - Prior items fail on unusual circuits (p ≥ 0.85 is still wrong in 15–24% of conflicts).

### R4: no anonymous internal nets as labels in the pinned plan
- **Change:** in src/n2s/studio/draft.py line 100, exclude nets of class `internal` (auto-named) from `label_nets`, as rails are excluded today, so the engine wires them in B, B′ and C.
- **Evidence:** removing internal labels gives +0.0039. draft.py:100 keeps every non-rail label net. 84/87 internal false positives are in complex drafts [C].
- **Expected effect:** about +0.004 for B; fewer layout-free complex drafts.
- **Measure:** offline, B with and without the filter on the 90 drafts. Also crossings and bends, since a wired net may add both.
- **Risk:** long wires and crossings in the 30–43-device circuits. Check readability.

### R5: what the draft is shown (pruning and re-presentation)
- **Change:**
  - (a) Hints (`drivers.draft_hints`, `DRAFT_HINTS`): keep only `relation` decisions with confidence ≥ 0.85. Drop the prior's orient, label and port_side hints: they are worse than Claude's own [P]. Proposed header:
    > # Hints: confident relations of the learned layout prior
    > Pairwise relations (a's position relative to b; y down) that a layout prior learned from official dev drawings predicts with confidence 0.85 or more; at that confidence they match the official drawing in about 9 of 10 dev cases. Follow them unless the circuit says otherwise.

    The bin rates are 0.934 on x and 0.876 on y [P].
  - (b) Exemplars:
    - pass `min_sim=0.6` from run_draft to the exemplars tool (add the argument to its schema in tools.py); below that, show none;
    - for the top exemplar, show the R1 transfer as a grid in the **query's** device names, not cut at 30 devices. Proposed header:
    > # Arrangement of a similar official drawing, transferred onto your devices
    > {id} ({type}, similarity {sim:.2f}); {cov:.0%} of your devices matched. Rows and columns of YOUR devices in that drawing:
    > r0: c0 M1 nmos gate L | c1 M2 nmos gate R | ...
    > Unmatched: ...
    > Use it as the starting arrangement where the circuits correspond; change it where your circuit differs.
  - (c) Brief: drop mirror@high from any "one row / mirrored" hint; say "bias distribution: place each output with the block it biases". Split cascodes into series-node and shared-node.
- **Evidence:**
  - The pilot's context moved only port_side [D, M], and the lens attributes the gain at sim ≥ 0.6 to exemplar port sides (0.832 vs 0.695) [P].
  - Copies below sim 0.6 lose [C].
  - Grids are truncated for 9 of the 41 close pairs [M].
  - Whether a weak exemplar shown as text hurts is unmeasured [P].
- **Expected effect:** unknown live. The upper bound is R1's +0.03 if Claude reproduced the transfer.
- **Measure:**
  - First run the knob ablations the pilot did not run: draft_only vs draft_only-noprior, -noex, -nobrief (probe30). This shows which section produced the port_side gain before pruning anything.
  - Then draft_only (new presentation) vs draft_only (old), on the close-exemplar pairs (21 in probe30).
  - Terms: row_ari, col_ari, port_side. Mechanism: the share of devices in the transferred slot.
- **Risk:**
  - Removing the port hints could remove the port_side gain if it came from them. Hence the ablations first.
  - Shorter prompt is a benefit; the full re-keyed grid lengthens prompts for complex circuits.

### R6: house-rule wording batch
This file is shared with LLM-direct, whose request is byte-identical to the draft's without context (a test checks it). Re-run LLM-direct with the new rules_sha and keep the old record.
- **H6.5** [C]. Replace with:
  > - H6.5 Ground: a local ground symbol at each ground pin (ground nets are drawn as several pieces joined by markers in {{pct:labels.by_class.rail_ground}} of dev cases). Supply: usually one wired rail along the top with one supply symbol (supply nets are drawn in pieces in only {{pct:labels.by_class.rail_supply}}); use local supply symbols only where the supply pins are far apart, as in large drawings. Do not request labels for rails. A rail that is a declared port keeps its iopin, placed at the rail's own edge: the supply's at the top beside its supply symbol, ground's at the bottom beside a ground symbol.
  - Expected +0.001 (a fanout rule) to +0.006 (supply as official).
  - The iopin sentence targets the 15/24 rail misses where a lone iopin is the rail's measured side, worth about 0.008 together [P].
  - Do **not** say "never an iopin": rails are declared ports in 86/90 decks and the gate emits PortMissing [C].
  - The size dependence (≤8 devices 3/18 … >20 devices 14/29) is [L]; measure it dev-wide in learn_conventions before quoting it.
  - The engine's rail policy must change the same way for B and C.
- **H2.1** [C]. Append:
  > Exception: a clocked pass switch - a MOS whose gate is a clock or phase and whose channel joins two signal nets, neither of them a rail - lies horizontally in the signal line it interrupts, gate up or down (16 of 22 such switches in dev90).
  - Effect ≈ +0.002, AnalogGenie only.
  - It reaches A only: B and C drop rotated transistors (`_pin_intent`) until the engine supports it.
- **H3.6** [C, ~0 DF-X; fixes wording that is wrong for 76 instances]:
  > - H3.6 A cascode device on a series node (the node joins only it and the device it cascodes) stands directly above (NMOS) or below (PMOS) that device in the same column ({{pct:rates.cascode_same_col@series}}). Where the node also feeds other devices (a folding or output node) designers stack it far less often ({{pct:rates.cascode_same_col@shared}}): place it with the branch its current follows.

  dev90 values: 32/44 and 31/76.
- **H4.1** [C, +0.002]. Append:
  > A bias-distribution mirror whose outputs feed different blocks is not drawn as one row: put each output device in the block it biases.
- **H1.3 / H4.2** [P, ~0]. Replace "usually to its left or below it" and "most often to their left" with:
  > beside the block it biases, on the side that keeps its gate line short (left {{pct:...}}: both sides are common)
- **H7.1** [P, +0.004–0.006, untested]. Append:
  > A port that drives only gates (a control voltage, a bias input) sits on the drawing edge nearest the gates it drives, never inside the drawing.
- **Measure:**
  - llm_direct with new rules vs old rules on probe30, and draft_only vs draft_only-norules for the method.
  - Mechanisms: supply drawn as one wired piece (official 55%, Claude 10/71 [L]); pass-switch horizontal rate; port-inside rate.
- **Risk:** each rule adds length; rates from small n (22 switches, 20 bias mirrors). Confirm dev-wide before quoting.

### R7: block composition guidance [P; ceiling +0.025, probably much less]
- **Change:**
  - Brief: a "Blocks" line listing the function groups, plus (only at sim ≥ 0.6) the transferred exemplar's block order and vertical or horizontal stacking.
  - New house rule:
    > - H1.5 A circuit of three or more blocks is drawn in two or more bands, not one long row: stack a block under or over the block it returns to (a latch with its preamplifier, the control loop with the power train), keeping inputs left and outputs right.
  - Plus the R3 `strip` finding.
- **Evidence:**
  - Official vertical block stacking in 13/31 pairs; Claude horizontal in 9 of those 13. Block counterfactual +0.071 on 31 pairs [P].
  - Comparator and converter rule texts rest on 2–3 examples [P].
- **Measure:** draft_only with vs without H1.5. Mechanism: aspect and inter-block vertical stacking rate on the 31 multi-block pairs.
- **Risk:**
  - Can break the left-to-right reading Claude currently gets right (inputs left of outputs agrees in 28/31 pairs [C]).
  - The rule's text is not measured on official drawings; add a learn_conventions key first.

### R8: brief understanding additions [each ≤ +0.003; partly confirmed]
- **Symmetric relations:**
  - add common-gate pairs (0 of 49 official pairs listed), shared-drain pairs and diff-like pairs to `structures`, each with its measured mirror rate (from R2);
  - show a per-structure "drawn mirrored in X% of dev cases" rather than the existence confidence (mirror@high is mirrored only 0.46) [C].
- **Feedback detection:** brief.py:862 should also flag R/C at depth gap 1 that bridge two stages, as "compensation/feedback element". Give no orientation cue: official bridging caps lie horizontal in only 21/48 [P].
- **Coupled windings:** parse K lines (task #52) and report "coupled windings L1–L2 (k=…)" [P, 1 pair].
- **Converters:** a switching-converter hypothesis in brief.hypotheses, naming the power train (switch → inductor → output) as the main path [P, 3 pairs].
- **Measure:** draft_only vs draft_only-nobrief. Mechanism: mirrored rate of the newly listed pairs.
- **Risk:** a longer brief for a small effect.

### R9: type conventions, measure before writing [P/L]
- **What to measure:** add learn_conventions keys over all dev official drawings, per source:
  - comparator latch axis (above/below vs right of the preamp);
  - bandgap core side;
  - LDO band count;
  - SC ladder orientation.
- **Rule:** write a type rule only where one side exceeds about 70% across sources. The bandgap core-left convention is AnalogGenie style, not a general rule [P].
- **Why:** these types have no close exemplar (switched_capacitor 0/3, oscillator 0/8, rf 0/4, comparator 2/8 at sim ≥ 0.55 [C]), so text is the only channel there.

### Summary of expected effects (over 90, DF-X)

| rank | change | expected | tag | measured how |
|---|---|---|---|---|
| R0 | metric artefacts | +0.012 (not a real improvement) | C | re-score |
| R1 | exemplar-transfer candidate C | +0.030 (CV) | C | offline, 90 pairs |
| R2 | mirror pairs (B′ + finding + H3.7) | +0.007–0.009 mechanical; ceiling +0.040 | C | offline B vs B′; live mechanism |
| R3 | arrangement checker → look→fix / gate | grids fixed; prior +0.01 if followed | C/P | live, vs draft_random_fix |
| R4 | internal-label filter in the pinned plan | +0.004 | C | offline |
| R5 | prune hints, gated re-keyed exemplars | unknown; ≤ R1 | P | knob ablations first |
| R6 | house-rule batch | +0.001–0.006 (rails), +0.002 (switches), rest ~0 | C/P | rules_sha comparison |
| R7 | block composition | ≤ +0.025 ceiling | P | mechanism on 31 pairs |
| R8 | brief additions | ≤ +0.003 each | P | -nobrief |
| R9 | type rules | measure first | P/L | learn_conventions |

The confirmed, LLM-free part (R1 + R2 + R4) is worth about +0.04 → about 0.68. Anything beyond that depends on Claude acting on guidance it barely used in the pilot.

---

## 3. What not to do
- **Do not hand Claude the prior's plan to edit, or use the prior as a planner.** Realised alone it scores 0.539 vs 0.631 (14 wins / 68 losses) [C]. Its label and port proposals are worse than Claude's [P].
- **Do not copy or show exemplars below sim 0.6.** The copy loses in 42/44 pairs below 0.55. Do not filter by type instead: the type-mismatch effect is a similarity confound [P].
- **Do not add a global gate-side rule.** "Gate faces net" gives −0.001, "outward from centre" matches only 50–51%, "all gates left" gives −0.067 [C].
- **Do not remove or demote existing structure rules (H3.1–H3.5).** Claude's rates were measured with them in the prompt [P].
- **Do not tell Claude to draw rails without iopins.** The gate fails with PortMissing [C].
- **Do not use a ">30% of nets by label" flag.** It fires on 22 official drawings [C].
- **Do not drop rails from label_f1.** DF-X −0.007 [C].
- **Do not add a "bridging caps lie horizontally" default.** Official 21/48 [P].
- **Do not add stack-level hints.** Claude already over-applies "upper level above": 84.5% vs 78.7% [P].
- **Do not use device-name order.** It is 51% [P].
- **Do not write the AnalogGenie bandgap "core left" as a general rule** [P].
- **Do not add flow-direction guidance.** Claude matches the official direction [C].
- **Do not quote 0.94 as headroom.** Twin DF-X is 0.785 [C].
- **Do not judge single changes by DF-X on probe30.** The paired half-width is about 0.034 [D].

## 4. What cannot be measured offline (needs a live run)
- **Compliance.** Whether Claude follows H3.7, H6.5, H2.1, H1.5, the re-keyed exemplar grid, or any R3 finding. Every gain for A above is a ceiling.
- **Context sections.** Which section produced the pilot's port_side gain. The knob ablations were never run.
- **Selection.** How the learned selection treats C and B′. It can be computed offline on the pilot's candidate sets, but this has not been done.
- **Deliverability and cost** with the new grid gate and longer findings: repairs, calls, gate failures on 30–43-device circuits.
- **Run-to-run variance.** No repeated runs exist.
- **Readability and acceptability.**
  - Readability of C, B′ and wired internal nets can be measured offline with drawcheck, but has not been.
  - Acceptability needs raters. The visual lens is one rater on 30 pairs.
- **Generalisation** to val and test, especially non-AnalogGenie sources. Also whether sim 0.6 holds outside dev90.
- **Lens-only numbers.** Port-loss split by cause (45/22%), supply labelling by circuit size, per-class port-side rates by topology, the 132 gap-1 bridging passives, and the 25 structure-free pairs holding 25% of the loss. All are [L] and not used for ranking.

## Files
- Per-type and per-tier means from the records: <session scratch>/llmdiag/spec/per_type2.py
- Pilot per-term deltas and bootstrap CIs: <session scratch>/llmdiag/spec/pilot_terms.py and <session scratch>/llmdiag/spec/pilot_ci.py
- Gated-copy results per type × tier come from <session scratch>/llmdiag/context/out/real_rows.json (computed with inline commands, no saved script).
- Code locations cited:
  - src/n2s/studio/house_rules: /home/user/Netlist2Schematic/src/n2s/studio/knowledge/house_rules.md
  - /home/user/Netlist2Schematic/src/n2s/studio/prompts.py (LOOK_REQUEST, DRAFT_HINTS)
  - /home/user/Netlist2Schematic/src/n2s/studio/drivers.py (draft_hints l.922, run_draft l.1007, HINT_LINES l.130)
  - /home/user/Netlist2Schematic/src/n2s/studio/draft.py (l.100 label_nets, _pin_intent)
  - /home/user/Netlist2Schematic/src/n2s/studio/brief.py (l.862)
  - /home/user/Netlist2Schematic/src/n2s/topo_sim.py (_grid_text l.304, exemplars min_sim l.350)
  - /home/user/Netlist2Schematic/src/n2s/baselines/llm_direct7.py (XSCHEM_FORMAT)
  - /home/user/Netlist2Schematic/src/n2s/drawcheck.py (_finding l.438)
