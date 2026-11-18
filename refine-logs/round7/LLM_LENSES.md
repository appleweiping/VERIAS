# Layout-judgement diagnosis: the four lens reports and the verifier's verdicts (dev_confirm90, 2026-11-18)

Raw reports behind LLM_SPEC.md. Scratch scripts are not in the repo; the methods each report describes are re-implemented in src/ where adopted.

The structures lens: how the official drawing and Claude's delivered draft arrange each structure the brief recognises.

Claude's own drafts reach DF-X 0.631 on the 90 dev pairs (LLM-direct). The engine reproduces the official arrangement at 0.94 (oracle_pin), so the gap is 0.309. Claude does already draw most structures the way the official drawings do. The one structure convention it breaks often, and that DF-X pays for, is mirroring: symmetric devices get their gates on the same side. Even a perfect arrangement inside every recognised structure would close only 12% of the gap. The rest lies in where the blocks sit relative to each other, and the brief says nothing about that.

**Scope**
- Data: the 90 pairs of dev_confirm90, comparing Claude's delivered drafts (runs/r7/dev/llm_direct) with the official drawings.
- What was measured: the 577 structure instances that `n2s.studio.brief.structures` finds. 65 pairs have at least one; 25 pairs have none.
- Definitions: rows and columns use 0.35 of each drawing's own device pitch, as in DF-X and in `scripts/r7/learn_conventions.py`, so the official rates can be compared with the house-rule numbers.
- Mirror correction: where DF-X matched Claude's drawing as a left-right mirror image (tau_x < 0), Claude's left/right is flipped before comparing.
- Check: recomputing DF-X from the files reproduces the recorded df_named on all 90 pairs.

## 1. Conventions per structure type

| type (instances) | convention | official | Claude | agreement per instance |
|---|---|---|---|---|
| diff_pair (76) | halves on one row | 92% | 99% | 91% |
| | halves mirrored (opposite gate sides) | 84% | **67%** | 75% |
| | gate style | outward 58, same side 8, inward 4 | outward 51, **same side 24** | 77% |
| | halves adjacent | 88% | 87% | 87% |
| | which half is on the left | — | — | 76% |
| tail (83) | on the rail side of its pair | 92% | 89% | 95% |
| | centred under the pair | 61% | 58% | 77% |
| mirror (68) | one row | 82% | 79% | 85% |
| | reference at an end of the row | 74% | 87% | 84% |
| | reference side (left / right) | — | — | 65% |
| | gates facing each other (2 devices) | 36/41 | 22/37 (15 same side) | 67% |
| mirror_load (41) | one row | 95% | 95% | 95% |
| | on the drain side of the pair | 80% | 85% | 95% |
| | each device directly above its pair half | 54% | 71% | 73% |
| load (30) | on the drain side of the pair | 97% | 97% | 100% |
| cascode (120) | stacked (one column, right vertical order) | **51%** | 60% | **61%** |
| | vertical order right | 86% | 90% | 91% |
| stack (13) | stacked | 62% | 69% | 77% |
| inverter (15) | stacked, PMOS above | 87% | 100% | 87% |
| cross_coupled (12) | level, mirrored | 100% | 100% | 100% |
| bias_branch (83) | outside the devices it biases | 70% | 81% | 87% |
| | leg (diode and feeder) in one column | 60% | 78% | 68% |
| | diode position relative to its users | — | — | 64% |
| | side of the drawing | — | — | 59% |
| clocked_switches (19 with 2+ transistors) | devices upright | 47% | 100% | 47% |

Pass switches are the clocked MOS whose channel joins two signal nets. The official draws 16 of 22 horizontally; Claude draws none of its 827 MOS horizontally.

**What Claude already follows:**
- pairs, cross-coupled pairs and mirror loads on one row;
- tails on the rail side of their pair;
- loads on the drain side;
- PMOS above NMOS;
- vertical order of stacks.

**What it breaks:**
- **Mirroring.** This is the main break. Of the 893 official mirror pairs (the DF-X pair_recall definition), Claude keeps 45%. It draws 42% on the same row but with both gates on one side, and leaves 13% off the row.
  - It sets xschem flip=1 on 29% of transistors; 42% of the official transistors have the gate on the right.
  - Row neighbours of the same type, official vs Claude mirrored rate:

    | relation | official | Claude |
    |---|---|---|
    | shared gate and source (a mirror) | 84% | 54% |
    | shared source (a differential pair) | 73% | 41% |
    | shared drain | 86% | 48% |

- **Horizontal pass switches.** Claude never draws one.
- **Cascode stacking.** Agreement is only 61%, but the official itself stacks just half of what the brief calls a cascode.
- **Side choices.** Bias-branch side, mirror-reference side and tail centring are close to coin flips. Claude over-applies the "left" defaults: bias branch in the left third 47/83 times vs 35/83 in the official.

Gate sides cannot be fixed with one global rule:
- "The gate faces its net" (H2.2) matches only 68% of 742 official transistors. Applied to Claude's drafts it changes DF-X by −0.001.
- "Gates face outward from the drawing's or the row's centre" matches 50–51%.
- "All gates left" costs −0.067.

The official choice depends on the pair relation, so pairwise rules are needed.

## 2. Brief precision

Share of listed structures that the official drawing arranges as that structure:

| type | criterion | rate |
|---|---|---|
| diff_pair | level and mirrored | 82% (high confidence 93%, medium 78%) |
| tail | on the rail side | 92% |
| load | on the drain side | 97% |
| mirror_load | one row | 95% |
| cross_coupled | level and mirrored | 100% |
| inverter | stacked | 87% |
| mirror | one row | 82%, but high confidence only 60% (12/20) vs medium 92% |
| bias_branch | outside its users | 70% |
| **cascode** | **stacked** | **51%**: series node with 2 pins 73% (32/44); branching node with more than 2 pins 41% (31/76) |

High-confidence mirrors are mostly bias-distribution mirrors whose outputs feed different blocks, so "one row" is the wrong instruction for them.

## 3. Brief recall

- **Mirrored row neighbours (443 across 58 pairs):** the brief covers 43%; `recognize().sym_pairs` covers 24%.
  - Missed almost completely: devices whose sources sit on the same rail (68 pairs, 3% covered), shared gate with different sources (51, 2%), shared drain (38, 8%), other symmetric halves (49, 6%).
  - Claude mirrors 68% of the covered ones and 46% of the uncovered ones.
- **DF-X mirror pairs (893):** the brief covers 26%. By tier: simple 70%, medium 34%, complex 22%.
- **Vertical stacks the official draws (269):** the brief covers 55%. Most of the uncovered ones are PMOS-over-NMOS branches (80), which Claude keeps anyway (75%).

## 4. DF-X loss attributable to structures

| what is set to official | DF-X gain | n |
|---|---|---|
| Every structure: positions and orientation | +0.054 (+0.037 over all 90, 95% CI +0.027..+0.048) | 62 pairs |
| Random device groups of the same sizes (control) | +0.004 | 62 pairs |
| Positions only (orientation as Claude drew it) | +0.008 anchored at the group centre; −0.003 anchored at a group member | 62 pairs |
| Gate side of the structure transistors only | +0.031 (CI +0.023..+0.041) | 90 pairs |
| Gate side of every transistor | +0.040 (CI +0.030..+0.051; complex pairs +0.069) | 90 pairs |
| Rule: Claude knows which neighbours are symmetric, applies "shared gate → inward, else outward" | +0.012 (with the official style: +0.018) | 90 pairs |
| Same rule, only on pairs the current brief covers | +0.006 | 90 pairs |
| Clocked switches (largest per-type gain) | +0.051 | 9 pairs |

The all-structures gain closes 12% of the 0.309 gap to 0.94 (dev_probe30: 16%).

Why so little is left inside structures:
- Pairs of devices within one structure are only 9.4% of all device pairs.
- They carry 6–14% of the order and same-row/same-column disagreements with the official drawing.
- 86–94% of those disagreements are between blocks or involve a device in no recognised structure.
- The 25 pairs without any recognised structure hold 25% of the total loss.

Structure agreement and DF-X correlate (Spearman 0.68, n=62), but that is correlation, not cause.

## 5. Cause per finding

| finding | cause category |
|---|---|
| Mirroring not applied | guidance |
| Symmetric pairs missing from the brief | understanding (brief analysis) |
| Cascode over-reporting, high-confidence bias mirrors | understanding (brief precision) |
| Bias and mirror side choices | guidance (the "left" wording) |
| Horizontal pass switches | engine: the method's engine draws every transistor upright, so a draft's horizontal switch is dropped; Claude also has no rule for it |
| Most of the gap (between blocks) | guidance: a block plan from exemplars or the prior is missing |

Selection (cause b) does not apply to LLM-direct: it delivers the first version that passes the gate.

## What I could not measure

- **Response to the fixes.** No model calls were allowed, so every gain above comes from editing Claude's finished drafts. Whether Claude actually follows new rules or feedback is untested.
- **Wires and labels.** The edits move or mirror devices only and do not reroute, so label_f1 and port_side are held fixed in every counterfactual.
- **Position counterfactuals.** These depend on the drawing's frame. One fix moved structure devices into Claude's drawing, the other moved Claude's arrangement into the official drawing. They bracket the position share from about 0 to an inflated value. A random-group control is included for both.
- **Claude's reasoning.** I did not analyse Claude's notes in the reply.
- **Small samples.** Clocked switches cover 9 pairs, switched-capacitor 3, CMFB 1.

## Files

All in <session scratch>/llmdiag/structures/:
- Main tables: report_tables.md (all 90 pairs) and report_tables_probe30.md (the 30-pair subset).
- Measurement: measure.py writes instances.jsonl, pairs.jsonl and recall.jsonl; analyze.py writes summary.json.
- Other scripts, each with its own .out file: orient_cf.py, gate_rules.py, gates.py, neighbours.py, neighbour_recall.py, mirror_rule_cf.py, cf2.py, decompose.py, side_choices.py, name_order.py.
- Shared helpers and checks: common.py, check_dfx.py, sanity_cf.py, rows_view.py.

-----

# Flow lens: signal flow, ports, supplies, feedback, labels (Claude LLM-direct vs official, dev90)

The short answer: Claude already gets signal direction and rail polarity right. The flow-lens loss sits in four places:
- ports on nets the house rules give no side, mostly as a consequence of where devices were placed;
- a house rule (H6.5) that mis-states the supply convention;
- label decisions that are mostly metric and style noise;
- internal-net labels on complex circuits, which are Claude breaking its own rule.

## Scope and method
- **Data.** The 90 dev_confirm90 pairs (30 simple, 30 medium, 30 complex), with Claude's scored version (`v<k>/drawing.json`) against `reference.json`.
- **Scoring.** Scored exactly as `run_direct.py` does (`fidelity.score` with the identity map). The recomputed DF-X equals the recorded value for all 90 pairs (max difference 0.0).
- **Circuit understanding.** Taken from `brief.brief_data`: net classes, inputs/outputs, signal depth, feedback, structures.
- **Read-only.** No model calls were made. All scripts and outputs are under `<session scratch>/llmdiag/flow/`:
  - Scripts: `extract.py`, `extract2.py`, `extract3.py`, `extract4.py`, `grid.py`, `topo_ports.py`, `exemplar_test.py`.
  - Per-pair rows: `per_pair*.jsonl`.
  - Tables: `analyze*.out`, `grid.out`, `topo_ports.out`, `exemplar_test.out`, `summary.json`.
- **"DF-X points".** For each term, the mean over pairs of (1 - term) / n_terms. The eight terms sum to 1 - DF-X = 0.369.

## 1. Where DF-X is lost, by term (n=90)
| term | mean | DF-X pts lost | twin-transcription ceiling (n=31) |
|---|---|---|---|
| tau_x_abs | 0.650 | 0.046 | 0.874 |
| tau_y_pos | 0.684 | 0.042 | 0.892 |
| row_ari | 0.480 | 0.069 | 0.796 |
| col_ari | 0.504 | 0.066 | 0.745 |
| orient_inv | 0.718 | 0.037 | 0.803 |
| pair_recall | 0.605 (n=58) | 0.032 | 0.837 |
| port_side | 0.714 | 0.037 | 0.878 |
| label_f1 | 0.675 (n=85) | 0.040 | **0.472** |

**By tier.**
- port_side: simple 0.79, medium 0.73, complex 0.63.
- label_f1: simple 0.58, medium 0.77, complex 0.67. Simple is lowest because tiny label sets make F1 swing to 0 or 1.

**By type.**
- port_side is lowest for power (0.55, n=17).
- label_f1 is lowest for amplifier (0.31, n=13) and highest for comparator (0.89, n=8) and data_converter (1.0, n=5).

**By dataset.**
- label_f1: analoggenie 0.82, analogretriever 0.48, image2net 0.58, amsnet 0.24.
- port_side: analoggenie 0.61, analogretriever 0.82.

## 2. Signal flow is right
- **Direction.** For devices ordered by brief depth vs x rank (n=53 pairs with a depth order), the official mean tau is 0.35 and Claude's is 0.32. Both drawings have a clear trend (|tau| > 0.2) in 29 pairs, and the direction agrees in all 29.
- **H1.2 (inputs left of outputs).** Holds in 40/48 official and 40/48 Claude drawings.
- **Main path.** The longest main path has the same x-order sign in 38/41 pairs.
- **Mirror orientation.**
  - Device pairs on the main path carry only 2.6% of the tau_x loss.
  - A mirrored Claude drawing would match port sides better in only 6/90 pairs.
- **Vertical polarity.**
  - Supply sits above ground in 65/65 Claude drawings (official 63/65).
  - tau_y < 0 in only 3/90 pairs.
  - 84% of the y-order loss is between devices that are not channel neighbours, i.e. row assignment of separate branches, which is not a flow question.

**Where flow does matter: the overall pattern.** Each drawing was classified as left-to-right (LR), symmetric with inputs at the outside (sym_in), symmetric with inputs in the middle (sym_out), flat, or right-to-left (RL).
- Official: LR 30, sym_in 9, flat 9, sym_out 3, RL 2.
- When Claude's pattern matches the official (34/53): tau_x_abs 0.81, DF-X 0.66.
- When it differs (19/53): tau_x_abs 0.35, DF-X 0.51. 13 of these 19 are complex circuits.
- Whether the circuit has differential inputs or outputs does not predict the pattern: fully differential official drawings split sym_in 6, LR 7, other 5.

**Splitting the x-order loss.**
- 52% is between devices with no signal depth (bias and reference branches).
- 36% is between devices at different depths. Per device pair this loss is 0.56 on complex circuits vs 0.15 on simple ones.
- 12% is between devices at the same depth.

**Can the nearest exemplar fix the pattern?** Tested offline with the family-excluded dev exemplar (n=46):
- Exemplar-1's pattern matches the official in 29/46, the same as Claude's own 29/46. Always choosing LR gets 27/46.
- Where Claude was wrong, the exemplar was right in 9/17.
- At similarity ≥ 0.8 (n=8): exemplar right 5, Claude right 3.
- So exemplar guidance is only promising at high similarity, and n is small.

## 3. Ports (port_side 0.714; 0.037 DF-X pts)
**Reference port and marker nets by class (hit = Claude has a side in common with the official):**
| class | n | hit | DF-X pts | share |
|---|---|---|---|---|
| bias | 76 | 45% | 0.0084 | 23% |
| out | 95 | 73% | 0.0077 | 21% |
| rail_ground | 93 | 84% | 0.0061 | 16% |
| in | 84 | 69% | 0.0056 | 15% |
| other (control voltages) | 39 | 23% | 0.0055 | 15% |
| rail_supply | 64 | 86% | 0.0025 | 7% |
| clk | 19 | 58% | 0.0014 | 4% |

**By rule category.**
- Classes with no side rule (bias, other, clk): 0.0153 (41% of the port loss).
- (i) Claude off its own rule: 0.0087.
- (ii) Official off the rule: 0.0090.
- Both off the rule: 0.0041.

**Placement vs port policy (non-rail misses: 132 nets).**
- Port beside its own devices, but those devices are on another side than in the official: 76 nets, 0.0166 DF-X (45% of the port loss).
- Devices on the official side, but the port placed elsewhere: 35 nets, 0.0082 (22%).
- Both: 21 nets.
- Claude puts ports at their devices' side as often as the official does (inputs 0.87 vs 0.86).
- Reading Claude's ports by nearest edge, as `plan_from_drawing` does, lifts non-rail hits only from 0.58 to 0.60.

**Topology-conditioned sides the house rules omit** (90 pairs; official vs Claude):
| port kind | official | Claude | hit |
|---|---|---|---|
| Gate-only control ports (VCONT, VCTRL, U/L, VSTO; n=20) | L 48%, T 30% | L 20%, T 35%, interior 25% | 0.20 |
| Driven bias/reference outputs (n=18) | B 39%, R 31% | L 53% | 0.44 |
| Gate-only bias ports (n=57) | T 39%, L 31% | L 30%, T 25%, interior 23% | 0.44 |
| Clock ports | L 44%, R 25% | L 68% | 0.58 |

**Power circuits.**
- Supply-like VIN: the official puts it on top in 5 and on the left in 4. Claude's choice is unrelated (4/9 agree).
- Claude puts LDO VOUT at the top in 5 cases where the official has it on the right.

**Differential port pairs.** Same-side vs opposite-side agreement is 14/22 for inputs and 10/17 for outputs. The official puts the two halves on opposite left/right sides in 7/22 input pairs and 7/17 output pairs.

## 4. Rails
- **Supply.**
  - One wired piece in 39/71 official drawings (55%; dev-wide 72%) vs 10/71 for Claude.
  - Claude draws 398 supply markers vs 109 in the official.
  - The cause is H6.5, which says "local supply and ground symbols at each pin" while its own figure says supply is labelled only 28% of the time. This is a house-rule mismatch (category ii).
  - Official supply labelling grows with circuit size: ≤8 devices 3/18, 9–20 devices 9/24, >20 devices 14/29. Claude: 9/18, 23/24, 29/29.
- **Ground.** Official 70 label nets vs Claude 87 (18 FP).
- **Rails as I/O pins.**
  - Claude adds an iopin for VDD in 70/71 rail nets and for ground in 90/98; the official has 0/169. The LLM-direct prompt causes this: "every declared port needs an ipin/opin/iopin".
  - In 32 drafts ground is drawn only with net labels. The VSS iopin then becomes the rail's measured side, and 12 of the 15 ground-side misses fall in these drafts.
- **In the method,** `plan_from_drawing` drops rails from the label nets, so the rail policy is the engine's. The H6.5 fix must also go into the engine's rail policy.

## 5. Labels (label_f1 0.675)
**False positives and negatives by net class:**
| class | TP | FP | FN |
|---|---|---|---|
| internal | 2 | 87 | 1 |
| other | 88 | 27 | 7 |
| rail_supply | 26 | 29 | 0 |
| bias | 39 | 20 | 4 |
| rail_ground | 69 | 16 | 1 |
| out | 11 | 10 | 4 |
| in | 12 | 9 | 1 |
| clk | 14 | 0 | 0 |

**Internal nets (category i, Claude breaking H6.2).**
- 84 of the 87 internal-net FPs are in complex drafts.
- Net labels per complex pair: Claude 45.5 vs official 10.1.
- 12 drafts join ≥50% of their non-rail nets by labels, including 4 pure label grids (ag-2456, ag-2460, ag-2533, i2n-1347; all power, 30–43 devices). Grid drafts score DF-X 0.496 vs 0.56 for other complex drafts.

**Why amplifiers and amsnet score so low.**
- In 10 pairs the official has no label nets while Claude has some, so F1 is 0. Six of these are amplifiers; analogretriever accounts for 11/23 empty official sets and amsnet for 2/4.
- Amplifier FPs: rails 18, bias 10, internal 10, against only 10 official label nets in total.
- These are textbook-style figures that wire everything. The house rules come from the analoggenie-heavy dev population (analoggenie label_f1 is 0.82).
- Two transcriptions of the same figure agree at only 0.47, so this term is mostly style noise.

**Counterfactual label policies (offline relabelling; DF-X change):**
| policy | DF-X change | label_f1 |
|---|---|---|
| No internal-net labels | +0.0041 | 0.707 |
| Supply labelled iff ≥6 pins, ground always | +0.0047 | 0.701 |
| Both of the above | +0.0091 | 0.736 |
| Rails exactly as the official | +0.0168 | 0.791 |
| Official rails + no internal labels | +0.0221 | 0.835 |
| No net labels at all, rails by rule | −0.013 | 0.546 |

Even the best case, official rails plus no internal labels, lifts amplifiers only from 0.31 to 0.45.

## 6. Feedback and compensation
- The brief's paths.feedback found no passive feedback elements in any of the 90 pairs, because it requires a depth gap of at least 2 (brief.py:862).
- All 132 bridging resistors and capacitors have a gap of 1. Examples are the Miller caps Cm1/Cm2 in the LDOs.
- **Orientation.** Bridging caps are horizontal in 21/48 official drawings vs 11/48 for Claude.
- **Vertical position.** Agrees for 90/132 bridging passives and for 29/51 feedback transistors.
- **Cost.** Two-terminal axis mismatches cost at most 0.0116 DF-X (bridging passives at most 0.0027), so this is a small lever.

## 7. Cause split for this lens
- **(i) Claude violating its own house rules.**
  - Internal-net labels and label grids on complex circuits (H6.2).
  - Outputs at the top in power circuits.
  - Inputs or rails placed off-rule in 8+8 nets: 0.0087 DF-X.
  - Bridging caps drawn vertical (H2.3).
- **(ii) House rules that differ from the official drawings.**
  - H6.5 supply convention.
  - No side rule for bias, control and clock ports (0.0153 DF-X).
  - Bias labels (H6.2, 57%) do not fit textbook figures.
  - "Outputs right" is too simple for fully differential circuits.
  - The LLM-direct prompt's rail iopins.
- **(iii) Reference noise.**
  - Official off its own rules: 0.009 DF-X of the port loss.
  - Twin-transcription ceilings: port_side 0.878, label_f1 0.47.
  - Official flows right-to-left in 2/53 pairs; supply below ground in 2/65.
- **Understanding (brief).**
  - Miller/compensation elements are never flagged.
  - VIN is classed as an input even when it feeds transistor channels.
  - No arrangement pattern is given, only depth.
- **Placement.** About 45% of the port loss follows from device placement, not port policy.

## 8. Fixes, in order of expected value
1. **Port sides by topology (H7.1 + brief).** Gate-only control ports go left; driven bias outputs go right or bottom; gate-only bias ports go to the top or left edge nearest their gates; never inside the drawing. Re-measure these dev-wide in learn_conventions by class × topology. Expected ≈ +0.005 DF-X.
2. **Rewrite H6.5 and the engine rail policy.**
   - Ground: local symbols at each pin.
   - Supply: one top rail with a single symbol below ~20 devices, local symbols above that or when the exemplar does so.
   - LLM-direct and draft prompt: rails as n2s_vdd/n2s_gnd with lab=<rail>, never as iopins.
   - Expected +0.005 (rule) to +0.017 (best case), plus about +0.004 on ground sides in LLM-direct.
3. **Internal-net labels.**
   - Filter auto-named internal nets out of `plan_from_drawing` label_nets (draft.py:100).
   - Tell Claude in the draft prompt that the engine routes the wires.
   - Flag drafts that join more than 30% of non-rail nets by labels.
   - Expected +0.004 DF-X, and fewer layout-free complex drafts.
4. **Metric.** Report label_f1 without rails and treat an empty reference set as undefined. Twin agreement of 0.47 shows the term is mostly noise.
5. **Brief.**
   - Flag Miller/compensation R/C at depth gap 1.
   - Call a channel-fed VIN a "supply input".
   - Add a flow-pattern line from the exemplar, binding only at similarity ≥ 0.8; small, unproven offline.
6. **Look→fix checklist.**
   - Every port sits on the drawing edge beside its devices.
   - Every output is on the right edge, not the top corner.
   - If the serving devices are interior, move the devices, not the port.

## What I could not measure
- **Claude's intent.** Only the .sch files and gate checks exist; there are no reasoning traces.
- **Live effect of the fixes.** All counterfactuals are offline relabellings or re-scorings, not re-runs with a brief, exemplars or the proposed rules.
- **Port-side rates by topology dev-wide.** I measured them on the 90 pairs only; learned_conventions breaks them down by name class only.
- **Rail policy in the method.** The method's rail and port behaviour comes from the engine; I found no oracle_pin records in runs/r7/dev (only the older 30-pair `oracle.jsonl`: label_f1 0.693, port_side 0.893).
- **Device roles.** My role labels (path, bias, feedback, ...) are heuristics built on the brief's structures.
- **Signal depth.** Flow patterns need brief depth, which exists in only 53/90 pairs; flat and passive circuits have none.
- **Official images.** I did not view any official drawing images (none are stored); I viewed one Claude render (i2n-1347).


-----

# Lens "visual": why Claude's drafts differ from the official drawings, by type

## What I did
- **Pairs:** 36 of the dev_confirm90 pairs (dev only; no val or test references opened):
  - every switched_capacitor (3), comparator (8), data_converter (5) and rf (4) pair;
  - the 6 worst power pairs and the 4 worst reference_bias pairs;
  - 6 pairs with DF-X above 0.8.
- **Rendering:** both drawings use the same pure-Python renderer (`n2s.io.render.drawing_to_svg`):
  - the official `reference.json`;
  - Claude's scored version `v<k>/drawing.json` (the gate's read-back, `scored_version`/`final` from `llm_direct.jsonl`).
  - The xschem fallback was not usable for the references (their pins do not fit the house symbols), so both sides show devices as boxes with pin stubs.
  - I read every side-by-side image, and Claude's full-size image where the side-by-side was too small.
- **Circuit analysis:** my own reading of each `input.sp` deck.
- **Quantitative checks on all 90 pairs** (scripts below):
  - wired vs label connectivity;
  - aspect ratio;
  - switch orientation;
  - block-level ordering;
  - two counterfactuals: blocks moved to official positions, and supply as a bus;
  - sub-circuit block pin sides;
  - rail style.
- **Verification of my scoring code:** Claude keeps the deck's instance names, so devices match by name. My placement terms reproduce the recorded DF-X terms exactly (mean |diff| 0.000).

**Files** (all under `<session scratch>/llmdiag/visual/`):
- `render_all.py` writes the side-by-side images to `png/<group>__<pair>.png`, plus `png/<pair>_ref.png` and `png/<pair>_cand.png`.
- `pair_notes.json` holds the per-pair judgements.
- `structmetrics.py` writes `structmetrics.json`: split/islands/aspect/switch orientation/parked ports for 90 × 2 drawings.
- `blocks.py` writes `blocks.json`: inter- vs intra-block agreement.
- `blockcf.py`: the block-position counterfactual.
- `bjtpos.py`: bandgap core position.
- `blockpins.py`: sub-circuit pin sides.
- `rails.py`, `rails2.py`: rail style and its counterfactual.

**What I could not measure:**
- No model calls were made, so the effect of any fix on Claude's drafts is estimated only by counterfactual re-scoring, never by a re-run.
- The "acceptable to a competent designer" verdicts are one rater's judgement (mine), not a panel.
- Blocks are approximated by the official drawing's wire-connected groups. That gives 29/90 pairs with at least 2 blocks; single-wire-tree circuits get no block split.
- The box renderer hides symbol shapes, so judgements about polarity and symbol look are limited.
- I did not open the brief, exemplar or prior outputs for these pairs, so "this context would fix it" is reasoned from what those modules contain, not tested.
- ag-748 is not deliverable (a preamp `gain` parameter is missing), but it was scored, so it is included.

## Per-pair notes (DF-X, cause, acceptable?)

### Switched capacitor
| Pair | DF-X | Circuit | Official | Claude | Cause | Acceptable |
|---|---|---|---|---|---|---|
| i2n-1880 | 0.305 | Two-stage SC ladder converter | Ladder: switch rows horizontal, caps vertical between rows | The ladder transposed into one 6:1 strip of switch–cap–switch columns; 4-pin switch symbols add control labels | Different but valid + strip | Borderline |
| i2n-810 | 0.515 | Parasitic-insensitive and toggle SC resistors | Series chains horizontal | Floating cap C1 stood vertical, so the chain becomes a staircase; the toggle circuit matches | Misapplied H2.3 | No (first circuit) |
| i2n-2032 | 0.570 | 3:1 series-parallel converter, two phases | Caps in vertical side rails, switches as rungs | Caps in a horizontal top chain | Different but valid | Yes |

### Comparator
| Pair | DF-X | Circuit | Official | Claude | Cause | Acceptable |
|---|---|---|---|---|---|---|
| ar-5191 | 0.382 | LM339 window comparator | Comparator symbols, inputs left, wired-OR pull-up | Generic 4-pin box puts the inverting input on the right; X2's divider ends up top right; ports overlap | Generic block symbol + dense | No |
| ag-1054 | 0.398 | Auto-zeroed comparator | Splits the main input pair from its loads (unusual) | Input switches → both pairs sharing loads → followers → output amp, auto-zero above; clock ports parked; 2.8:1 | Different but valid; reference unusual | Yes |
| ag-1080 | 0.504 | Multi-path dynamic comparator | Latch centred and mirrored | Preamp/inverter blocks grouped as official; latch as a 6-column row with routed cross-couplings and an empty quadrant | Latch convention + dense | Borderline |
| ag-1060 | 0.558 | ECL latched comparator | Bias chain on the right edge | Core ≈ official; bias chain on the left; tau_x 0 | House-rule conflict H1.3/H4.2 | Yes |
| ag-1077 | 0.568 | Double-tail dynamic comparator | Latch below the preamp | Latch to the right | Different but valid (stage axis) | Yes |
| ag-923 | 0.715 | CM-sense injection | — | Same left-to-right flow | Minor | Yes |
| ag-1047 | 0.728 | Double-tail comparator | Latch above the preamp | Latch to the right | Different but valid | Yes |
| ag-748 | 0.849 | Bipolar latched comparator | — | Close to official | Minor | Yes |

### Data converter
| Pair | DF-X | Circuit | Official | Claude | Cause | Acceptable |
|---|---|---|---|---|---|---|
| ag-3036 | 0.339 | SC integrator with op-amp block | Textbook horizontal signal line with horizontal pass switches; C2 over the op-amp | Vertical switches make a staircase; C2 vertical at the output; INN on the right of the generic block | H2.1 conflict + symbol | No |
| ag-3030 | 0.416 | Same | Same | Same | H2.1 conflict + symbol | No |
| ag-3352 | 0.585 | SC integrator + transistor op-amp + bias | Official block layout | Official block layout; series switches vertical | H2.1 | Yes |
| ag-3303 | 0.665 | Same family | Same | Same; series switches vertical | H2.1 | Yes |
| ag-3257 | 0.791 | Same family | Bias bottom left | Series switches vertical; bias on the other side | H2.1 | Yes |

### RF
| Pair | DF-X | Circuit | Official | Claude | Cause | Acceptable |
|---|---|---|---|---|---|---|
| ag-1103 | 0.339 | Concurrent combining PA | Two mirrored PAs face a central shared transformer | Strip; PAs stacked; output secondary Ls isolated far right; inputs on the right of the generic blocks | Misread function + coupling not parsed + symbol | No |
| ag-591 | 0.602 | Two-stage injection-locked divider | Transformer load to the right | Stages in a row as official; transformer box above; inductors staggered | Different but valid + symbol | Borderline |
| i2n-647 | 0.683 | Three-stage FET amplifier | VG/VD buses | Same structure; VG/VD by labels | — | Yes |
| ar-1876 | 0.780 | Common-base TIA driver | — | Near-identical; row ARI 0.49 (metric noise) | — | Yes |

### Power (6 worst)
| Pair | DF-X | Circuit | Official | Claude | Cause | Acceptable |
|---|---|---|---|---|---|---|
| i2n-1347 | 0.322 | CW7800 regulator, 37 devices | Fully wired | Label-only grid | Give-up on a dense circuit | No |
| ag-1446 | 0.393 | Single-inductor stage | Horizontal power spine VSTO→XMP3→LRX→XMP2→VOUT | Vertical half-bridge legs with a vertical inductor | H2.1/H2.3 + power train not recognised | Borderline |
| ag-1223 | 0.399 | Converter with current-sense loop | Power train in the centre, control above and below | 5.5:1 strip, bias first, power nodes as labels | Power train not the main path | No |
| ag-1324 | 0.404 | Converter variant | Power stage top left, horizontal | Control blocks as a top row; power-stage staircase bottom right | Power train not the main path | No |
| ag-2526 | 0.411 | LDO | Two bands | One long row of PMOS-over-NMOS columns; empty quadrant; pair not mirrored | Strip | Borderline |
| ag-2456 | 0.446 | LDO, 43 devices | Two bands, wired | Label grid sorted by device kind | Give-up on a dense circuit | No |

### Reference/bias (4 worst)
| Pair | DF-X | Circuit | Official | Claude | Cause | Acceptable |
|---|---|---|---|---|---|---|
| ag-1758 | 0.538 | Bandgap with op-amp block | Gate bar; op-amp between branches | Same column strategy; VG by labels; op-amp moved down | Different but valid | Yes |
| ag-1474 | 0.555 | Bandgap | Core left, bias generator right | Bias left, core right | House rule "bias left" | Yes |
| ag-1750 | 0.568 | Bandgap | Core \| amp \| bias | Bias \| amp \| core; NMOS input pair dropped below the cascode stacks | House rule "bias left" + intra-block | Borderline |
| ag-1694 | 0.570 | Bandgap | Core \| amp \| bias | Reversed; PNPs inside the amp area | House rule "bias left" + intra-block | Borderline |

### What works (DF-X above 0.8)
| Pair | DF-X | Circuit | What matches | Acceptable |
|---|---|---|---|---|
| ag-648 | 0.848 | 5-stage ring oscillator | 5 cells left to right, as official | Yes |
| i2n-1733 | 0.818 | Charge pump | Same row/column grid | Yes |
| ar-4478 | 0.853 | BJT diff amp + gain stage | Same; label_f1 0 only because rails are local symbols where the official uses buses | Yes |
| ar-3982 | 0.838 | Cascode BJT amp | Same | Yes |
| ag-1154 | 0.986 | Delay cell | Same placement; messier routing that DF-X ignores | Yes |
| lt_Notch_and_band_suppress_filters | 0.917 | Notch / band-suppress filters | Same parallel branches | Yes |

**Tally of the 30 targeted pairs:**
- acceptable: 14 (DF 0.398–0.849, mean 0.642);
- borderline: 7 (mean 0.479);
- not acceptable: 9 (DF 0.322–0.515, mean 0.396).

Primary causes in the same 30:
- different but valid arrangement: 11;
- house-rule conflict: 10 (bias side 4, vertical switches or power devices 6);
- misread function: 4 (transformer combiner, two power trains, series SC cap);
- dense, label-grid or strip: 4;
- tool symbol: 1 (and it contributes in 3 more).

## Cross-type quantitative findings (all 90 pairs)
1. **Block composition is the gap, not drawing inside blocks.**
   - Inside blocks: |tau_x| 0.696 and tau_y+ 0.744 (n=90).
   - Between blocks: tau_x 0.113 (n=29) and tau_y 0.424.
   - The official stacks blocks vertically in 12 of 29 pairs; Claude lays out 8 of those 12 horizontally.
   - Moving Claude's blocks to the official block positions, keeping Claude's own drawing inside each block, raises DF-X from 0.557 to 0.636 on these 29 pairs.
   - Drawing the blocks as the official does, but at Claude's positions, gives 0.653.
2. **Complex drafts are strips.** Median aspect 2.68 vs 1.71 official in the complex tier. Wide drafts average DF 0.551 (n=24) vs 0.660 (n=66).
3. **Label-only grids.** 4 of 17 power pairs (30–43 devices) have 100% of their devices isolated. In 66 of 90 runs the first draft was delivered without a look at the picture, and H6.4 is not a gate finding.
4. **Pass switches.** Clocked series MOS switches are horizontal in 16/22 official cases and 0/22 in Claude's.
5. **Bandgaps.** The BJT core is on the left in 6/7 official AnalogGenie bandgaps, and on the right in Claude's. Inter-block tau_x is -1.0 in 5/5.
6. **Sub-circuit block pins.** Only 45% of 106 pins are on the official side, because the symbol orders pins as in the .subckt port list.
7. **Coupling dropped.** K coupling statements are not parsed (ag-1103 shows 16 inductors and no coupling).
8. **Rail style.** H6.5 tells Claude to use local supply symbols, but the supply is a bus in 39/65 official supply nets; Claude splits 29 of those. The DF-X effect is only +0.006.
9. **DF-X vs acceptability.** Acceptable and unacceptable drafts overlap heavily in DF-X. The label grids average 0.448 vs 0.501 for the other complex power drafts, and DF-X does not measure routing.

## Per-type summary: what Claude gets wrong, and what would fix it
- **Comparator.**
  - Wrong: stage 2 (the latch) goes to the right of the preamp instead of above or below it on the shared axis (ag-1047, ag-1077). Latches are drawn as routed rows instead of a mirrored cross-coupled core (ag-1080). Bias chains go left (ag-1060). Comparator subcircuits are generic boxes whose inputs exit on the right (ar-5191).
  - Fix: block-composition guidance with comparator exemplars (latch stacked on the preamp axis, mirrored core); a comparator/op-amp symbol, or role-based block pins.
- **Switched capacitor and data converter.**
  - Wrong: H2.1 is applied to pass switches; series floating caps are stood vertical; the SC ladder is transposed into a strip.
  - Fix: an H2.1 exception for series switches, using the brief's existing clocked_switches structure tagged as series or shunt. A strip-ratio finding in the look-fix feedback.
- **Power.**
  - Wrong: label-only grids on large netlists; the power train is not treated as the main path; single-row strips instead of two bands.
  - Fix: a gate or look finding for label-only devices and nets; positions-only drafting; a brief power-train structure plus a converter house rule; a two-band rule for LDOs.
- **Reference/bias.**
  - Wrong: block order is mirrored (bias left vs the official's core-left convention); op-amps inside bandgaps are misplaced.
  - Fix: a bandgap type rule; reword H4.2 as a weak default (left 53%); same-type exemplars.
- **RF.**
  - Wrong: transformer and combiner structure is invisible because coupling is not parsed.
  - Fix: a brief fact for coupled-winding groups and a transformer house rule. The other RF drafts are acceptable.
- **What works.** Single-block textbook archetypes (diff amps, cascodes, ring cells, charge pumps, filter branches) already match the official. Further device-level rules will not move these; composition rules, type rules and checks will.

**Mapping to the lead's categories:**
- (a) Engine: only the sub-circuit block symbol and the K-coupling parse.
- (b) Selection: no look step and no label-only finding, so non-schematics were delivered.
- (c) Understanding and guidance:
  - block composition;
  - type conventions (bandgap, converter, SC, transformer);
  - house-rule wording (H2.1, H4.2, H6.5);
  - strip ratio.


-----

# Lens: context. What information could move Claude's arrangement toward the official drawing

All estimates are offline: no model calls. Data: the 90 dev_confirm90 pairs only, with the official dev drawings of these pairs and of their exemplars; no val or test reference was opened. The prior is the hold-out prior (`models/r7/layout_prior_devholdout.pkl`). Every drawing was realised with `engine7.realize_plan` (time_limit 5, `N2S_CPSAT_WORKERS=1`, 2 processes) and scored with DF-X under the identity map, the same as `df_named`.

**Calibration.** Realising the official drawings pinned, the same way, gives oracle_pin 0.940, matching the lead's 0.94. Claude's raw drafts score 0.631 from the records; re-realising them pinned gives claude_pin 0.640.

Scripts and outputs are in `<session scratch>/llmdiag/context/` (outputs in its `out/` folder).

## 0. Where the gap is: one plan component swapped for the official one (n=90)

Start from Claude's pinned draft and replace one part of its plan with the official drawing's:

| variant | DF-X | gain vs claude_pin [95% bootstrap] | simple / medium / complex |
|---|---|---|---|
| claude_pin | 0.640 | – | – |
| official slots (rows, cols, xy) | 0.850 | **+0.210** [+0.184, +0.236] | +0.191 / +0.179 / +0.259 |
| official orientation (gate side, flip, axis, first) | 0.691 | +0.050 [+0.041, +0.061] | +0.031 / +0.043 / +0.078 |
| official label nets and port sides | 0.673 | +0.033 [+0.026, +0.040] | +0.012 / +0.030 / +0.055 |

The engine itself is not the bottleneck: claude_pin minus raw = +0.009 [+0.002, +0.016], with 33 wins, 46 ties and 11 losses (`out/hybrid.txt`).

## (a) The learned prior (hold-out)

Setup: 11,821 candidate device pairs over 90 circuits. A pair's relation is x (left / same column / right) and y (above / same row / below), tie 0.35 pitch, the prior's own training labels. Claude's relations come from its delivered drawing. On x, each source is scored after the better global left-right flip, because DF-X ignores mirroring.

**Overall agreement with the official drawing:**

| source | x | y |
|---|---|---|
| prior | 0.659 | 0.747 |
| Claude | 0.710 | 0.725 |
| copy of the top exemplar | 0.667 | 0.663 |

**By prior confidence bin (prior vs Claude agreement):**

| p bin | x: prior / Claude (n) | y: prior / Claude (n) |
|---|---|---|
| < 0.5 | 0.438 / 0.645 (1252) | 0.404 / 0.565 (1637) |
| 0.5–0.7 | 0.595 / 0.686 (6083) | 0.603 / 0.580 (3019) |
| 0.7–0.85 | 0.756 / 0.737 (3189) | 0.787 / 0.690 (2179) |
| 0.85–0.95 | **0.934 / 0.818** (1223) | **0.876 / 0.801** (2232) |
| ≥ 0.95 | 0.959 / 0.838 (74) | 0.975 / 0.945 (2754) |

**Prior confident, Claude disagrees: who matches the official?**
- At p ≥ 0.85: the prior is right 85% on x (n=211) and 76% on y (n=420); Claude 14% and 17%.
- At p ≥ 0.7: prior right 58% on x (n=1065) and 67% on y (n=1070).
- The y conflicts are mostly inverted stacks (Claude draws a PMOS below the NMOS it connects to: 44) and stacked devices flattened into one row (NMOS/NMOS, PMOS/cap, current source/NMOS).
- They are concentrated in complex circuits (244 of 321 on y, 169 of 208 on x) and in power, reference_bias and comparator.

**Offline combination.** Taking the prior's relation wherever p ≥ 0.7 raises agreement on x from 0.710 to 0.726 and on y from 0.725 to 0.764. Mapping per-circuit agreement onto tau_x and tau_y (r = 0.88 and 0.86) predicts only about +0.01 DF-X. Row and column ARI are not modelled, so the true effect may be somewhat larger.

**Prior as a planner.** Realised alone with the soft placer, the prior scores 0.539 vs Claude 0.631 (14 wins / 68 losses).

**Conclusion.** The prior is a good checker and a poor planner. Feed back only its p ≥ 0.85 relations that the draft breaks: a median of 6 y items in 51 circuits and 3 x items in 35. Do not hand Claude the tau 0.7 proposal to edit.

## (b) Exemplars: copying the official arrangement of the top 3

**How the exemplars were chosen.** Exactly as the method would call `topo_sim.exemplars(k=3)`: family excluded, near-duplicates (sim ≥ 0.99) excluded. Note: this needs a session-like object whose `.name` is the pair id. A bare Circuit is named `dut`, and then the pair itself is returned at sim 1.0.

**How the copy works.**
- My own matcher (`matcher.py`) pairs query devices with exemplar devices. It scores kind class, Weisfeiler-Lehman structural colours (rounds 1–3), the classes of the nets on each pin role, and recognised structural roles (diff pair, mirror, cascode and so on), with a small name tie-break. Scores are propagated over neighbours for 4 rounds, then a Hungarian assignment picks the matches. Nets are matched by votes from the matched devices' pins.
- `plan_from_drawing(exemplar official, exemplar circuit, pin=True)` is re-keyed to the query's names (rows, cols, orient, axis, first, flip_h, xy, label nets, port sides). Unmatched devices are filled in by pinplace.

**Matcher quality.**
- Device coverage: mean 0.82, median 0.85; 6% of copies cover under 0.5 (the engine then refuses to pin them).
- It agrees with all 866 devices that have a unique structural colour in both circuits.
- Matching a circuit to itself reproduces oracle_pin (5 pairs checked).
- The name tie-break changes 28% of matches on average (median 9%), so the copy numbers are a lower bound.

**Results by tier and type (mean DF-X):**

| group | n | Claude raw | claude_pin | copy, top exemplar | copy, pick by coverage×sim | copy, best of 3 (reference picks) |
|---|---|---|---|---|---|---|
| all | 90 | 0.631 | 0.640 | 0.555 | 0.561 | 0.616 |
| simple | 30 | 0.690 | 0.699 | 0.625 | 0.647 | 0.697 |
| medium | 30 | 0.674 | 0.683 | 0.553 | 0.554 | 0.606 |
| complex | 30 | 0.529 | 0.539 | 0.488 | 0.484 | 0.545 |
| power | 17 | 0.525 | 0.536 | 0.601 | 0.603 | 0.647 |
| reference_bias | 9 | 0.623 | 0.620 | 0.724 | 0.703 | 0.764 |
| data_converter | 5 | 0.559 | 0.560 | 0.716 | 0.783 | 0.783 |
| amplifier | 14 | 0.677 | 0.681 | 0.565 | 0.588 | 0.633 |
| comparator | 8 | 0.588 | 0.586 | 0.451 | 0.434 | 0.540 |
| oscillator | 8 | 0.710 | 0.740 | 0.462 | 0.475 | 0.505 |
| rf | 4 | 0.601 | 0.620 | 0.430 | 0.446 | 0.458 |
| switched_capacitor | 3 | 0.463 | 0.495 | 0.320 | 0.320 | 0.398 |

Other types: current_mirror 0.728 → 0.546; filter 0.667 → 0.524; logic 0.736 → 0.614; small_signal 0.743 → 0.523; other 0.733 → 0.445.

My comparator mean (0.588, n=8) includes the one non-deliverable pair, ag-748, at 0.849. The lead's 0.48 presumably uses another aggregation.

**Paired against Claude raw:**
- Copy of the top exemplar: −0.076 [−0.124, −0.027], 25 wins / 10 ties / 55 losses.
- Best of 3 (reference picks): −0.015 [−0.061, +0.031], 33 / 12 / 45.

**Similarity decides whether the copy helps** (correlation of sim1 with the gain over Claude: r = 0.575). The copy beats Claude in:
- 0 of 17 pairs with sim1 below 0.40;
- 2 of 27 with sim1 in 0.40–0.55;
- 11 of 24 with sim1 in 0.55–0.70;
- 12 of 22 with sim1 of 0.70 or more.

At sim1 ≥ 0.6 (41 pairs), the copy scores 0.684 against claude_pin 0.609 (21 wins / 15 losses).

| rule | DF-X |
|---|---|
| copy of the top exemplar if sim1 ≥ 0.6, else claude_pin | **0.674** (claude_pin 0.640; threshold tuned in-sample) |
| better of claude_pin and the top-exemplar copy (reference picks) | 0.694 |
| better of claude_pin and the best of 3 (reference picks) | 0.712 |

**DF-X terms, sim ≥ 0.6, copy of the top exemplar vs Claude.** The copy is better on every term:

| term | copy | Claude |
|---|---|---|
| tau_x | 0.738 | 0.649 |
| tau_y | 0.714 | 0.635 |
| row ARI | 0.583 | 0.446 |
| col ARI | 0.537 | 0.492 |
| pair recall | 0.602 | 0.518 |
| port side | 0.832 | 0.662 |

**Limits of exemplars.**
- In 29 of 90 pairs the top exemplar is a different circuit type; copying it scores 0.465 against Claude's 0.707.
- Claude's weakest types rarely have a close exemplar (sim1 ≥ 0.55): switched_capacitor 0/3, oscillator 0/8, rf 0/4, comparator 2/8.
- The gain is source-specific. With sim1 ≥ 0.6: analoggenie queries 0.666 vs Claude 0.544 (n=27, 18 wins); analogretriever 0.712 vs 0.699 (n=11); amsnet 0.742 vs 0.796 (n=3). Exemplars appear to teach the Gallery redraw style.
- Automorphism-invariant DF-X (n=64–66 where defined) tells the same story: copy 0.559 vs Claude raw 0.664.

## (c) Brief structures where Claude breaks a convention the official follows

**My structural pair check** (same-kind transistor pairs):
- diff: common source on a non-rail net;
- mirror: common gate and source;
- cg_pair: common gate, different sources;
- xc: cross-coupled.

A drawing "mirrors" a pair when the two are in the same row, apart in x, with opposite gate sides and the same drain direction, as in `fidelity._mirror_pair`. "Close" means |dx| ≤ 3 pitches in the official drawing.

**What happens to the close pairs the official mirrors:**
- The official mirrors 297 close structural pairs in 53 circuits.
- Claude breaks 127 of them (43%) in 29 circuits.
- 117 of the breaks are in the same row with gates on the same side (111 with both gates left); only 10 are in different rows.
- 92 are in power circuits; 75 are in 5 complex power circuits (ag-2460, ag-2456, ag-2533, ag-2455, ag-2526).

**Does the brief list the broken pairs?**
- It lists 59 of the 127 as a pair structure (46%): mirror@medium 23, mirror_load@high 14, diff_pair@medium 10, mirror@high 9, diff_pair@high 2.
- 68 are unlisted. These are diff-like pairs the brief does not report, and common-gate pairs (0 of 49 such official pairs are listed).
- Claude ran without the brief, yet keeps 67% of brief-listed pairs mirrored (122/181) vs 41% of unlisted ones (48/116).

**Gate-side habit.**
- Claude draws every transistor gate-left in 16 of 70 circuits; the official drawings do so in 7.
- In 8 circuits with at least 4 transistors, Claude never flips while the official mixes: orient_inv 0.58 vs 0.73 for the rest, DF-X 0.50 vs 0.64.
- Giving those 8 the official orientation adds +0.143.

**Should the brief's confidence drive an automatic check?** Not as it stands. Here is how often the official drawing mirrors each brief-listed two-device structure:

| brief structure | n | official mirrors it |
|---|---|---|
| diff_pair@high | 14 | 0.93 |
| mirror_load@high | 35 | 0.91 |
| mirror@medium | 34 | 0.88 |
| diff_pair@medium | 51 | 0.76 |
| mirror@high | 13 | 0.46 |
| mirrors with more than 2 devices | 85 | 0.46 |

**DF-X at stake.** Fixing only pair recall for the brief-listed breaks would add +0.006, or +0.014 for all structural breaks. The orientation ceiling (+0.050) is the more relevant number.

## Other context sources checked

- **Proposal labels and ports.** propose's label nets and port sides are worse than Claude's: label-net F1 0.41 (n=49 circuits) vs 0.58 (n=55); port side 0.52 vs 0.63 on the same 256 ports.
- **Stack levels in the brief.** The official draws the upper level above in 78.7% of 5,707 device pairs; Claude does so in 84.5% and already over-applies the rule. This is not a lever.
- **Device-name order.** Name numbering is a weak cue: the lower number sits to the left in 51% of analoggenie official pairs, and Claude is similar. Not a lever.

## Ranked recommendations

1. **Exemplar-copy candidate.** When the top exemplar has sim ≥ 0.6, add a pinned copy of its arrangement, made without a model call, and let selection choose. Expected about +0.03 in-sample; ceiling +0.05 to +0.07. Report the effect per source dataset.
2. **Orientation feedback in look-then-fix.** Flag pairs the brief lists with a high drawing rate (diff_pair high or medium, two-device mirror medium, mirror_load high) that are drawn in one row with gates on the same side, plus a gate-faces-net check. Give the drafter the brief's structures. Ceiling +0.05; most of it sits in complex power circuits.
3. **Prior conflicts as checks.** Feed back only the p ≥ 0.85 relations the draft breaks. Expected about +0.01 to +0.02.
4. **Filter what Claude is shown.** Exemplars only at sim ≥ 0.6; no statistics-based label or port defaults. For switched-capacitor, oscillator, RF and comparator circuits, write type-specific arrangement guidance into the brief and house rules, because no exemplar covers them.
5. **Brief changes.** Add a per-structure "draw as mirror pair" rate and a common-gate / cascode-pair structure, and stop using mirror@high as a drawing hint.

## What I could not measure

- What Claude would actually do if shown the brief, exemplars or prior. All gains here are ceilings or proxies, and thresholds were tuned on the same 90 pairs.
- The prior override's DF-X effect: only estimated through a regression on relation agreement, not realised.
- An ideal device matcher: the copy numbers are a lower bound; best_score is undefined for 24–26 pairs.
- Whether an analoggenie-only effect would hold on test.

## Files

`common.py`, `matcher.py`, `transfer.py`, `run_real.py`, `run_hybrid.py`, `prior_rel.py`, `analyze_prior.py`, `analyze_real.py`, `struct_check.py`, `struct_close.py`, `analyze_struct.py`, `gate_side.py`, `stack_check.py`, `propose_lp.py`, `matcher_check.py`, `best.py`.

Outputs in `out/`: `analyze_real.txt`, `policy.txt`, `ex_detail.txt`, `analyze_prior.txt`, `prior_disagree_detail.txt`, `rel_to_df.txt`, `hybrid.txt`, `struct_close.txt`, `struct_precision2.txt`, `analyze_struct.txt`, `gate_side.txt`, `stack_check.txt`, `propose_lp.txt`, `matcher_check.txt`, `best.txt`, `name_order.txt`. Per-pair data: `real/`, `hybrid/`, `drawings/<pair>/*.json`, `real_rows.json`, `prior_rel_rows.jsonl`, `struct_rows.jsonl`.
## Verifier verdicts

- **partly**: [structures 1] Inside brief structures Claude already follows the positional conventions at about the official rate; moving structure devices to official positions gains about 0 DF-X; no new guidance needed.
  - Re-measured (structcf.py): structure devices (overlapping structures merged, tails/loads joined to their pair) set to official relative positions, Claude's orientation kept: +0.014 on the 65 pairs with structures, +0.010 over 90. That is small but not 0 (claimed +0.008). Cascodes are the exception: per-instance agreement 61% (73/120). The fix goes further than the data: the rates were measured with these rules in the prompt. So they support 'no new guidance', not removing or demoting the rules.
- **confirmed**: [structures 2] Mirroring (gate side) is the structure convention Claude breaks most; official gate sides give +0.040 DF-X; simple global rules do not fix it; proposed H3.7 neighbour rule.
  - orient.py: gate right Claude 284/991 vs official 421/991. Giving every transistor the official gate side: +0.040 [0.030, 0.051], n=90, 49 wins / 0 losses; complex +0.069. H2.2 'gate faces net': -0.001; random flips of the same count: -0.004. Pooled pair recall 398/893 reproduced, but 156 of the 495 misses are in 3 label-only grids (ag-2460, ag-2456, ag-2533). The 4 grids give 17% of the +0.040; excluding them, complex is still +0.067 (n=22). Metric note: one mirror decision counts in two terms (orient_inv and pair_recall). Rule wording is off: 84% is the mirrored rate, not the inward rate. Off
- **partly**: [structures 3] The brief recalls few symmetric pairs; Claude mirrors uncovered pairs less; add a 'symmetric_pair' structure to raise the rule gain from +0.006 to +0.012.
  - The covered-vs-uncovered mirroring gap fits context finding 8: Claude mirrors 67% of listed pairs vs 41% of unlisted ones. But a brief-free check (same-kind transistors adjacent in one row of Claude's own drawing; shared gate -> inward, shared channel -> outward) already gives +0.0086 [0.003, 0.015], n=90 (orient.py C_rule_all). That is more than the claimed brief-restricted +0.006 and close to the +0.012 oracle ceiling. So the brief extension adds at most ~+0.003 over a reference-free checker. The uncovered relations are also where official style is mixed (rail-shared sources: outward 39%, sa
- **partly**: [structures 4] Claude never draws a transistor horizontally; the official lays most clocked pass switches horizontally (16/22); the engine cannot (pinned plans drop rotated transistors).
  - Confirmed (clk.py): clocked MOS with both channel nets off the rails, official horizontal 16/22, Claude 0/22. All MOS: Claude 0/827 vs official 44/827. draft._pin_intent removes rotated transistors ('the engine draws transistors upright'). But it is 7 pairs (not 9), all AnalogGenie: ag-1054 gives 10 of the 22 devices (6 horizontal), and five data_converter pairs give 2 each. The cited switched_capacitor +0.118 is not about MOS switches: those 3 pairs use ideal switches. Their orientation is also broken by a pin-count artefact (see the verifier addition). Gain over 90 is small (~+0.002 to +0.00
- **confirmed**: [structures 5] The brief over-reports cascodes (official stacks ~half); split into series (2-pin node, 73% one column) vs shared-node (>2 pins, 41%).
  - casc.py: 120 cascodes in 30 pairs. Official same column 63/120 (53%); confidence high 8/16, medium 39/68, low 16/36. Two-pin node 32/44 (73%); more than 2 pins 31/76 (41%). Claude vs official agreement 73/120 (61%). Caveat on the fix: Claude already matches the split rates (2-pin: stacks 40/44 = 91%, over-stacking; >2 pins: 32/76 = 42%). So splitting the instruction mainly fixes wording; the DF-X gain is ~0, as the lens itself says.
- **partly**: [structures 6] Side choices inside structures are near coin flips; Claude over-applies 'left' defaults; DF-X value <= +0.005.
  - Not re-measured instance by instance. The bound fits my all-structure position counterfactual: +0.010 over 90 for every structure's positions together, so any single side choice is worth less. The proposed reworded rates rest on n=33-83 instances (feeder side 68% of 44). Fine as wording, but expect ~0 DF-X.
- **confirmed**: [structures 7] High-confidence brief mirrors are mostly bias-distribution mirrors that the official does not draw in one row (60% vs 92% for medium).
  - casc.py reproduces the counts exactly. Mirror level in the official: high 12/20 (60%), medium 44/48 (92%). Claude levels the high ones 10/20 and agrees 16/20. Two-device mirrors at high confidence are mirror pairs in the official only 6/13. n=20 is small; the gain is small (counterfactual about +0.002), but the one-row instruction is misleading for these.
- **confirmed**: [structures 8] Even a perfect structure-internal arrangement closes only ~12% of the gap; most of the gap is between blocks and among unrecognised devices.
  - structcf.py: all structures at official internal positions and orientation: +0.056 on 65 pairs, +0.040 over 90 (claimed +0.054 / +0.037). Orientation alone +0.032, positions alone +0.010. A random-group control with the same sizes gives +0.009 over 90 (claimed +0.004). My block counterfactual (finding 'visual 1') agrees that between-block placement matters. Caveat on the denominator: the 0.94 oracle_pin is not achievable headroom. Twin transcriptions of the same figure score only DF-X 0.785 (results/r7/metric_validation.json, n=31, AnalogGenie only). The fix (block plan from exemplars/prior) i
- **confirmed**: [flow 1] Global signal flow is not where Claude loses DF-X; inputs-left, polarity and mirror orientation match the official.
  - ports.py: devices on input ports left of output devices, official 26/31, Claude 29/31, agreement 28/31. Supply above ground is confirmed by the lens's own counts. Metric caveat: tau_x_abs and orient_inv are mirror-invariant, so DF-X can only charge a reversed flow through port_side. 'Not where it loses DF-X' is partly by construction. Claude does match anyway, so no flow guidance is needed.
- **partly**: [flow 2] When Claude picks a different flow pattern (LR / symmetric / flat) from the official, tau_x collapses, mostly on complex circuits; exemplar-1 predicts the pattern no better than Claude.
  - Recomputed from flow/per_pair4.jsonl (n=53). The pooled DF-X gap (0.66 agree vs 0.51 disagree) is tier-confounded: 13 of 19 disagreements are complex. Within complex it is 0.535 (n=10) vs 0.475 (n=13); within medium 0.683 vs 0.657 (n=11/3). The tau_x gap (0.69 vs 0.35 in complex) is partly built in, since the pattern is derived from x against depth. The exemplar test (29/46 vs 29/46) was not re-run. The lens itself rates the fix's evidence as weak.
- **partly**: [flow 3] Bias, control-voltage and clock ports carry ~41% of port_side loss; add topology-conditioned port sides.
  - ports.py (classes from brief.net_class): bias 36/81 hit (44%), clk 11/19 (58%), in 41/59, out 51/72, 'other' 42/82 (51%). Total port loss is 0.036 DF-X points per pair (claimed 0.037). Bias and clk reproduce. 'other' and the in/out counts depend on the classifier: the lens had other 9/39, so its 'gate-only control' numbers cannot be checked here. The proposed sides are weak: no proposed side exceeds ~48% official share in its class, n=18-57. Gain of +0.004-0.006 is plausible but untested.
- **partly**: [flow 4] Most port_side misses are placement errors (devices elsewhere), not port policy; nearest-edge reading does not recover them.
  - Total port loss reproduces (0.036 vs 0.037), but I did not re-derive the 45/22/23% cost split. It is plausible, given that port_side is measured against the drawing's own device extent. Not verified independently.
- **confirmed**: [flow 5] House rule H6.5 (local supply symbols at every pin) contradicts its own figure and the official one-piece supply; rails as official would give up to +0.017.
  - The rendered H6.5 says 'local supply and ground symbols at each pin' while quoting supply drawn in pieces in only 28%. labels.py: supply as label net, Claude 63/73 vs official 26/70; ground 87/98 vs 70/95. labelcf.py: rails exactly as official +0.0168 (exact match); supply only as official +0.0059 (29 pairs change, max +0.048). My fanout variant (supply labelled iff >= 6 pins, Claude's ground kept) gives only +0.001, below the claimed +0.0047. plan_from_drawing drops rails from label_nets (draft.py line 100), so the method needs the policy in the engine.
- **partly**: [flow 6] Low label_f1 on amplifiers/amsnet is mostly a metric artefact of empty reference label sets; report label_f1 without rails and treat empty sets as undefined.
  - Confirmed: 10/85 pairs have an empty official label set while Claude has >= 1 label (F1=0); 6 are amplifiers. Amplifier label_f1 is 0.31 (n=13) but 0.58 over the 7 with a non-empty official set. Treating an empty reference set as undefined raises mean DF-X by +0.010. The twin label_f1 of 0.472 (n=31) is confirmed. The other proposed change, label_f1 without rails, has the opposite effect: mean DF-X -0.007, and amplifier non-rail F1 is 0.11 (n=7). Outside the empty-set cases, Claude's non-rail labels really do disagree.
- **confirmed**: [flow 7] On complex circuits Claude labels anonymous internal nets, sometimes as a label-only grid; plan_from_drawing passes these labels into the pinned plan.
  - labels.py: 4 drafts have 100% of devices with no wire to another device on a signal net (ag-2456, ag-2460, ag-2533, i2n-1347; all power, 30-43 devices); official maximum 6%. Net labels per complex pair: 45.5 Claude vs 10.1 official. Removing internal labels: +0.0039 DF-X. draft.py:100 keeps every non-rail label net. Caveat on fix (3): a '>30% of non-rail nets joined by labels' flag fires on 22 of the 90 OFFICIAL drawings (Claude 26). Use > 50% (official 2, Claude 10) or the isolated-device share.
- **partly**: [flow 8] The LLM-direct prompt makes Claude draw rails as I/O pins; a lone iopin then becomes the rail's measured side; fix: rails only with n2s_vdd/n2s_gnd, never an iopin.
  - Mechanism confirmed: rails with a port symbol, Claude 162/171 vs official 0/165. fidelity._net_terms uses marker/port sides before net-label sides. 15 of the 24 rail misses are rails with a port but no power/ground marker; rail misses cost ~0.008. But the fix as worded would fail the gate: rails are declared ports in 86/90 decks. verify.compare_named emits PortMissing for a declared port with no port symbol, and n2s_vdd/n2s_gnd are xschem 'label' type. The engine itself puts a port on 73/74 rails (oracle_pin). Workable fixes: in DF-X, prefer power/ground marker sides for rail nets; or place th
- **partly**: [flow 9] The brief never flags passive feedback/compensation (depth-gap >= 2 rule); mark Miller R/C and draw them horizontally.
  - Code confirmed: brief.py:862 needs abs(depth[a]-depth[b]) >= 2. The numbers undercut the drawing cue: the official lays bridging caps horizontal in only 21/48 (44%), so 'lies horizontally' as a default would be wrong more often than right. Bound <= +0.003 DF-X. The 132 gap-1 count was not re-measured.
- **confirmed**: [flow 10] Part of the port-side disagreement is legitimate convention or reference noise; twin ceilings bound the headroom.
  - metric_validation.json reference_noise (n=31): port_side 0.878, tau_x 0.874, tau_y 0.892, label_f1 0.472, and overall DF-X 0.785. Caveat: the twins are AnalogGenie only. The overall twin DF-X of 0.785 also bounds the 'gap to oracle_pin 0.94' framing used in other findings.
- **partly**: [flow 11] Claude breaks the output-side rule in power circuits (LDO VOUT on top).
  - Power output ports (net_class 'out'): official R / Claude T in 4 cases (ag-1444, ag-1446, ag-2456, ag-2533) vs R/R in 9 (n=13). Two of the four are label-only grid drafts, whose fix lies elsewhere. Power port_side is 0.55 (n=17). Gain ~+0.002.
- **partly**: [flow 12] tau_y loss comes from row assignment of separate branches (84% of y loss between non-neighbours), a grouping problem.
  - Polarity part confirmed. The 84% figure is mostly base rate (ybase.py, 20,784 device pairs). Pairs sharing a non-rail channel net are 14% of pairs and carry 12% of y-order losses. The per-pair loss rate is 23% for neighbours vs 27% for others. So the statistic does not single out cross-branch grouping.
- **partly**: [visual 1] Most of the remaining gap comes from where Claude puts whole blocks; between blocks its x order is near random; moving block centroids to official gives +0.079 on 29 pairs.
  - blocks.py (official non-rail wired groups, 4 singletons in 852 devices): 31 multi-block pairs, 0.555 -> 0.626 (+0.071), +0.025 over 90. A random partition with the same block sizes gives 0.509 (-0.046), so the gain is block-specific. Official vertical stacking 13/31; Claude lays 9 of those out horizontally. Examples reproduce (ag-1080 0.50->0.78, ag-1324 0.40->0.68). But 'most of the gap' is not supported: by the lens's own converse counterfactual, intra-block drawing (+0.096) matters as much. Over 90 the gain is ~8% of the gap to 0.94. The raw inter-block tau_x (0.17) mixes in whole-drawing m
- **partly**: [visual 2] In AnalogGenie bandgaps the official puts the BJT core left; Claude reverses it because of H1.3/H4.2/H7.1; add a bandgap type rule.
  - bandgap.py: BJT centroid x official 0.05-0.17 vs Claude 0.53-0.87 in ag-1474/1518/1525/1546/1694/1750. But this is an AnalogGenie style, not a general convention. Over all dev reference_bias references, AnalogGenie has 131/156 in the left third. analogretriever has median 0.55 (1/12 left third), image2net median 0.39 (7/19), and Claude matches the two non-AG dev90 bandgaps. ag-1474 is close to a whole-drawing mirror (global tau_x -0.72), so its reversal costs little in DF-X. The causal link to H1.3/H4.2 was not tested.
- **confirmed**: [visual 3] Claude draws every clocked MOS series switch vertically; the official draws them horizontally; add an H2.1 exception and label switches series/shunt.
  - Same count as structures 4: 16/22 official horizontal vs 0/22 Claude, in 7 pairs. ag-3036 and ag-3030 are manifest type data_converter with orient_inv 0.25. The effect is small and concentrated: AnalogGenie only, ~+0.002 mean, as the lens itself says. brief.structures does emit clocked_switches with a pass/rail count.
- **confirmed**: [visual 4] 4 power drafts are label-only grids that passed the gate and were delivered without Claude seeing the picture; 66/90 first drafts delivered; H6.4 is not a gate finding.
  - The 4 grids are confirmed. 66/90 records have final == 0. llm_direct7.run breaks at the first deliverable version and sends the PNG only when the file is not correct. drawcheck has no 'device connected only through labels' code. One exception: ag-2460 was delivered as v1 after v0 failed (named_ok False, PNG sent), so Claude did see a picture there.
- **partly**: [visual 5] In converters Claude does not treat the power train as the main path; add power-train recognition and a converter house rule.
  - The block counterfactual numbers reproduce: ag-1324 +0.28, ag-1223 +0.13, ag-1444 +0.135. brief.hypotheses has entries for bandgap, latch and RF/LC but none for a switching converter. The diagnosis itself rests on 3 visually inspected AnalogGenie pairs, and the proposed rule text is not measured on dev official drawings.
- **partly**: [visual 6] Claude's complex drawings are much wider than the official ones, and wide drafts score lower (0.551 vs 0.660).
  - Median aspect ratios reproduce: complex 2.68 vs 1.70, medium 1.95 vs 1.44, simple 1.29 vs 1.21; 24 drafts are > 1.5x the official aspect. The 0.551 vs 0.660 gap is tier-confounded (14 of the 24 are complex). Within tier: simple 0.721 wide vs 0.684 rest (reversed, n=5/25), medium 0.597 vs 0.690, complex 0.474 vs 0.578. The association holds only for medium and complex, and it overlaps with block placement.
- **partly**: [visual 7] The generic block symbol puts ports in .subckt order half left / half right, a tool limit that forces awkward layouts.
  - The LLM-direct symbol table does define n2s_sub<n> as p0.. with the first half left and the rest right. blockpins.py (14 name-matched blocks, 12 pairs): pin side agrees with the official 27/62 (44%), 48% allowing a block mirror. But the engine already has role-sided named-pin blocks (symbols.subckt_symbol / block_pin_side), so this limits the LLM-direct baseline and the drafts, not the method's engine. Block pairs score lower within simple (0.555 n=12 vs 0.78 n=18), but that is association, not a measured cause.
- **partly**: [visual 8] K (mutual coupling) statements are dropped when parsed, so Claude cannot see a transformer (ag-1103).
  - Confirmed: 4 dev90 decks have K lines (ag-1103, ag-1157, ag-591, i2n-2188), and load_design produces no coupling device; netlist.py has no K handling. But the LLM-direct prompt includes the raw deck with the K lines, so for the baseline 'therefore cannot see' does not follow; only the brief and the engine are blind to coupling. The evidence is 1 pair; +0.34 is an oracle intra-block counterfactual.
- **confirmed**: [visual 9] H6.5 makes Claude split supply nets the official draws as one wire; supply as bus where official gives +0.006.
  - labelcf2.py: supply decisions as official give +0.0059 mean, 29 pairs change (claimed 23), max +0.048. The rule text contradiction is confirmed (see flow 5).
- **partly**: [visual 10] DF-X does not separate acceptable alternatives from unacceptable drawings; label-only grids score about as well as genuine drafts.
  - Grid DF-X 0.448 vs 0.501 for the other 9 complex power drafts (and 0.542 for other complex drafts). DF-X ignores routing and connectivity by design (ag-1154 0.986). The acceptability verdicts come from a single rater on 30 targeted pairs, so the range overlap is subjective. The proposed connectivity term (isolated-device share: official max 6%, the grids 100%) is well founded.
- **partly**: [visual 11] Claude's judgement is good on single textbook archetypes; failures are in block composition and type-specific conventions.
  - 'The 6 pairs above 0.8' refers to the lens's 30-pair subset. Over all 90, 17 pairs score > 0.8: 11 simple, 5 medium, 1 complex (ag-648). That supports the direction (good where the circuit is one archetype), but the claim is a prioritisation judgement, not a measurement.
- **confirmed**: [context 1] Most of the gap is in slots (+0.210 official slots), orientation +0.050, labels/ports +0.033; re-realising Claude's draft adds only +0.009.
  - rescore_ctx.py re-scored the saved realised drawings against the references, with the same results: claude_pin 0.6401, h_slots 0.8497, h_orient 0.6906, h_labport 0.6726, oracle_pin 0.9397, raw 0.6312. Caveat: 'slots' are the official rows, cols and xy, and 4 of the 8 DF-X terms (plus pair_recall's row test) are pure position functions. So slots dominating is largely built into the metric. The achievable ceiling (twin DF-X 0.785) is lower than 0.94.
- **confirmed**: [context 2] Copying the top exemplar helps only at topo_sim >= 0.6; an LLM-free gated candidate scores 0.674 vs 0.640 (threshold tuned in-sample).
  - gate_cv.py: the in-sample curve peaks at 0.6 (0.674). Choosing the threshold leave-one-out still gives 0.674; 5-fold CV over 50 repeats gives +0.030 mean gain over claude_pin (range +0.015..+0.034). At sim1 >= 0.6 (n=41): ex1 0.684 vs claude_pin 0.609, gain +0.075, bootstrap CI [+0.022, +0.134], 22 wins / 18 losses. The gain is concentrated in AnalogGenie power, reference_bias and data_converter pairs (see context 4).
- **partly**: [context 3] Exemplars need a similarity cutoff before Claude sees them; type-mismatched exemplars hurt; weakest types have no close exemplar.
  - Copy loses in 42/44 pairs below sim 0.55, and coverage at sim >= 0.55 by type reproduces (SC 0/3, osc 0/8, rf 0/4, comparator 2/8). The type-mismatch effect is mostly a similarity confound: mismatched mean sim 0.42 vs 0.64. Below sim 0.45 the copy loses about as much with a matching type (-0.24, n=9) as without (-0.28, n=21). All evidence is about pinned copying; whether a weak exemplar shown to Claude as context hurts was not measured.
- **partly**: [context 4] The exemplar gain is the benchmark's drawing style: almost entirely analoggenie queries with analoggenie exemplars.
  - At sim >= 0.6: AG->AG n=27, 0.666 vs 0.550. analogretriever->analogretriever n=8 also gains: 0.733 vs 0.679 (+0.054). Source and type are fully confounded. Every high-sim AG query is power, reference_bias, data_converter or comparator, the types where Claude is weakest. The non-AG high-sim queries are amplifier, logic, filter or current_mirror, where Claude is already good. 'Style' and 'Claude is weak on complex multi-block types' cannot be separated. Reporting per source is a sound recommendation.
- **partly**: [context 5] The hold-out prior's confident relations (p >= 0.85) are a reliable check where Claude disagrees (prior right 85% x, 76% y); about +0.01-0.02 DF-X.
  - Recount from context/out/prior_rel_rows.jsonl (11,821 pairs) reproduces it. Agreement: prior x 0.659, y 0.747; Claude x 0.710, y 0.725. On p >= 0.85 disagreements the prior is right 84.8% on x (n=211) and 76.4% on y (n=420). Overriding raises agreement from 0.710 to 0.723 on x and 0.725 to 0.746 on y. The prior excludes the 90 pairs' families (dev_subsets holdout_families), so no leakage. The DF-X gain is a regression extrapolation: device-pair relations are not independent, and the global x flip was chosen with the reference.
- **confirmed**: [context 6] Orientation, not rows, is where Claude breaks structure conventions; some large drawings never flip; official orientation adds +0.050 (+0.14 on never-flip circuits).
  - misc.py: 7 circuits with >= 4 transistors where Claude never flips while the official mixes (claimed 8); orient_inv 0.61 vs 0.74, official-gate-side gain +0.152. 4 of the 7 are the label-only grids and 5 are complex power, so 'never flips' is largely the grid fallback (they give 30% of the +0.040 orientation gain). Outside them the orientation loss remains (complex +0.067, n=22). The reference-free check is supported (+0.009, see structures 2).
- **confirmed**: [context 7] Brief confidence says whether a structure exists, not whether to draw it mirrored; mirror@high is mirrored only 0.46.
  - casc.py reproduces every rate: diff_pair high 13/14, medium 39/51; mirror_load high 32/35; mirror medium 30/34; mirror high 6/13. n=13 for the key cell is small.
- **partly**: [context 8] The proposal's label/port suggestions are worse than Claude's; exemplar port sides are better than both; stack levels would not fix vertical order.
  - Proposal vs Claude on the same 256 ports (0.520 vs 0.625) is from the lens's output, not re-derived. 'Exemplar port sides better than both' holds only for close exemplars. Over 90, ex1 port_side is 0.747 vs claude_pin 0.769 (worse), and 0.714 raw. At sim >= 0.6, ex1 0.832 vs 0.695 (n=41). The quoted best-of-3 0.800 picks the best exemplar using the reference (oracle). Stack-level counts not re-measured.
- **partly**: [context 9] Exemplar-copy numbers are a lower bound because device matching is uncertain among symmetric devices.
  - From best.json vs my identity re-score: automorphism-invariant scoring raises the copy by only +0.005 (0.554 -> 0.559, n=66) and Claude by +0.002. The copy-minus-Claude gap barely moves: -0.112 identity vs -0.109 best map (n=64). The bound is real but negligible.
- **confirmed**: [verifier addition] Part of the switched_capacitor weakness (0.46) is a DF-X artefact: Claude's switch symbol has 4 pins (p, n, cp, cn), the reference ideal switch has 2, so orientation_descriptor returns {} and no switch can ever agree.
  - switch_art.py: removing the extra control pins from Claude's switches for the descriptor gives i2n-1880 orient_inv 0.276 -> 0.517 (DF 0.305 -> 0.339), i2n-2032 0.375 -> 0.625 (0.570 -> 0.606), i2n-810 0.125 -> 0.875 (0.515 -> 0.622). switched_capacitor mean goes 0.463 -> 0.522 (n=3). vccs/vcvs 4-vs-2-pin cases are affected the same way (ar-10, ar-3941). Over 90 the effect is +0.0025; on the 'weakest type' it is +0.06.
- **confirmed**: [verifier addition] Baseline and data integrity for this verification.
  - Recomputed DF-X (identity map) for all 90 pairs matches runs/r7/dev/llm_direct.jsonl exactly (max diff 0.0). Means: 0.631; simple 0.690, medium 0.674, complex 0.529. comparator is 0.588 (n=8), not the 0.48 quoted in the brief. All exemplars used are dev with no same-family hits. Scripts and outputs: <session scratch>/llmdiag/verify/ (out/*.json). Not measured: any model-in-the-loop effect of the proposed guidance; the flow exemplar-pattern test; the port-cost split; the side-choice details.
