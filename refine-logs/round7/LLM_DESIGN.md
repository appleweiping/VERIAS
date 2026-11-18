# Round 7: design of the LLM module, and how we find out whether it helps

## The question from the project lead

Earlier rounds could not say why the LLM module helped so little. Round 2: the LLM chose the label nets; the gain
was a 16% crossing reduction against a matched control, and the LLM's intent survived selection in only 64–71% of
circuits. Round 6: an LLM floor plan gave +0.17 DF over the rules; the review loop, exemplars and brief added
nothing measurable; and plain LLM editor scripting matched the full system. Three explanations were never separated:

1. **Weak LLM.** The model's judgements about the drawing are not better than the defaults.
2. **Too simple a design.** The model was asked for too little, or in a form that did not use what it knows.
3. **Lost in transmission.** The model's judgements were right, but the engine could not realise them, or the
   selection step discarded them, so they never reached the delivered drawing.

Round 7 measures each explanation directly, and each measurement says what to fix:
- engine gap → add the capability;
- selection gap → fix the selection;
- understanding gap → improve the analysis and the drawing guidance.

## 1. Decision ledger: every LLM judgement is traced to the delivered drawing

Every decision the LLM makes is stored as a typed, checkable record. Examples:
`relation(M1 left_of M2)`, `orient(M3 gate=R)`, `group(input_stage: M1 M2 M5)`, `label(net vb1)`, `port_side(vout R)`.

After delivery, each record gets two bits:

| Bit | Meaning | How checked |
|---|---|---|
| honoured | the delivered `.sch` (re-read from disk) satisfies the decision | the plan-adherence readback (virtuoso-bridge's `verify_readback` idea) applied to our drawing IR |
| correct | the official drawing satisfies the decision | the same predicate evaluated on the reference |

The two bits partition the decisions, and each cell has its own remedy:

| | honoured | not honoured |
|---|---|---|
| **correct** | real LLM value | **engine or selection gap**: fix the engine or the selection |
| **wrong** | **understanding gap**: fix the analysis or the guidance | harmless |

The same ledger is kept for the learned prior's decisions and for the rules' defaults. "LLM value" can therefore be
stated relative to them: the decisions where the LLM is correct and the prior or the rules are wrong.

## 2. Division of labour: prior defaults, LLM edits

The round-6 LLM wrote whole floor plans from scratch in a large DSL. In round 7:

- The **learned prior** proposes a complete plan with a confidence on every decision. It is learned from 2.5k dev
  official drawings and covers pairwise relations, orientation, label nets and port sides.
- The **LLM** receives the netlist analysis brief together with that proposal. The brief states evidence levels:
  ports, labels, topology, symmetry and feedback, each marked high/low confidence (following the order in
  virtuoso-bridge's netlist skill). The LLM returns **edits** to the proposal, each with a reason. Typical edits
  are where semantic understanding matters:
  - function grouping and stage order;
  - which device pair is the differential input;
  - which branch is bias;
  - where the feedback path runs;
  - which long nets become labels.
- The engine (CP-SAT) realises the merged plan. Every soft rule it relaxes is reported back with RELAXED/CONFLICT
  diagnostics (the virtuoso-bridge planner provenance), so an edit the engine refuses is visible to the LLM and to
  the ledger.

## 3. Look → fix loop on the real drawing

The model looks at what is actually delivered:
- the render of the saved `.sch`;
- drawcheck findings with object ids and boxes;
- house-rule checks (rules written in the analog-canvas style, calibrated on dev official drawings).

It fixes problems with editor operations:
- move, flip, swap, mirrorOf;
- label a net;
- route-net with a trunk and taps;
- port side;
- or a plan edit that is re-realised.

Every operation goes through the same gate: stage → save → reopen → xschem re-netlist → verify (name-bound +
partition blame + LVS), twice. At most two review rounds (analog-canvas's rule). Anything left unresolved is
reported, not hidden.

## 4. Experiments that separate engineering, search and the LLM (same engine, matched budget)

| Arm | What it adds |
|---|---|
| E0 rules | the round-2 engine defaults (engineering baseline) |
| E1 rules + fixes | round-7 engine fixes: blocks, switches, JFETs, text/label geometry, router (engineering) |
| S1 E1 best-of-k | k seeds, picked by the selection score (search) |
| P1 E1 + learned prior | conventions from data (learning, no LLM) |
| S2 P1 best-of-k | prior + search |
| L1 P1 + LLM plan edits | LLM planning |
| L2 L1 + look→fix loop | LLM planning + check/fix loop |
| R1 P1 + random edits | matched control: the same number of edits as L1, random |
| R2 P1 best-of-(k·calls) | matched search budget for L1/L2 |
| O1 oracle plan | the plan read from the official drawing (exact transfer), realised by the engine: an upper bound that tests whether the engine *can* draw the right plan |
| O2 oracle selection | the best of all candidates by fidelity: tests whether selection discards good drawings |

Readout per dataset, type and complexity:

- **Engineering:** E1 vs E0.
- **Search:** S1 vs E1, S2 vs P1.
- **Learning:** P1 vs E1.
- **LLM:** L1 vs R1 and R2; L2 vs L1.
- **Headroom:** O1 vs the best real arm (engine ceiling); O2 vs the selected candidate (selection regret).

Every component is ablated. A component whose removal does not hurt on dev is redesigned or removed (the project
rule that every component must be useful).

## 5. Selection

Round 2 selected candidates by crossings and bends. Round 7 makes the selection score itself something learned from
dev official drawings. The score combines:
- the prior's log-likelihood of the drawing's relations;
- compactness close to the human distribution;
- the drawcheck penalties.

Selection regret (O2) is reported. If it is large, selection is the problem and is fixed before anything else.

## 6. Evidence from the first dev probes (2026-11-18), and the resulting design: draft → realise → look → fix

**Probe 1: one dev pair, i2n-114.** A two-branch common-source stage with Miller capacitor; the official figure is a
textbook figure.

| Drawing | DF-X | Notes |
|---|---|---|
| Round-2 rules engine | 0.54 | devices spread out; the stack RII–M6 is split across columns |
| LLM-direct | 0.90 | the mentor's editor-scripting approach on our gate: Claude writes the .sch with the house rules; deliverable on the first try, one call |

The direct drawing reproduces the textbook arrangement:
- RII directly above M6;
- Cc on the left feeding the gate;
- CII on the right;
- vout at the right edge.

**Probe 2: the learned prior on val pairs.**
- Its pairwise accuracy (x 0.71, y 0.79) is not clearly above the rules engine's own relations (mirror-invariant
  x 0.73, y 0.81 on 100 val circuits).
- Its high-confidence part is precise: x 0.86 and y 0.91 at p ≥ 0.7.

**Reading.** The model's own *drawing* judgement is the strongest single signal for "reads like the official figure".
Asking it only for label nets (round 2), or for a slot plan in a DSL (round 6), throws most of that judgement away.
The engine's value lies elsewhere:
- exactness;
- routing on complex circuits, where direct drawing fails (round 6: direct + loop was exact on only 65/96);
- systematic presentation fixes.

**Design.**
1. **Draft.** Claude drafts the drawing like an engineer: the direct xschem file, with the brief, the house rules,
   the prior's proposal and exemplars.
2. **Two candidates from one draft.**
   - **A:** the draft itself, if it passes the gate.
   - **B:** the draft's layout intent, extracted into an engine plan and realised exactly by the engine. The intent
     is rows and columns by clustering device centres (the same rule as `run7.oracle_plan`), device orientation,
     label nets and port sides. Candidate B exists whether or not the draft is exact, so Claude's placement survives
     even when its wiring is wrong.
3. **Look → fix** on the best candidate (the render plus findings), with plan ops or editor edits, each through the gate.
4. **Selection** by a reference-free score.

The ledger records which draft decisions reach the delivered drawing.

**Arms added.**

| Arm | What it is | What it tests |
|---|---|---|
| `llm_direct` | external baseline: the mentor's approach on our gate | – |
| `llm_draft` | candidates A + B, best by selection | – |
| `llm_draft_loop` | `llm_draft` + look→fix | – |
| `draft_plan_only` | candidate B only | whether the engine preserves the draft's intent |
| `draft_only` | candidate A only, i.e. `llm_direct` with the same prompt | – |

**Candidate B is realised pinned (2026-11-18, after review).** In the first build B's rows and columns were soft
targets (W_PLAN 6 against W_ORDER 60 and W_SYM 40), so on medium and complex circuits the engine re-arranged the
draft: B kept only 0.76 DF-X of the draft's own arrangement (complex 0.53). B is now read with
`plan_from_drawing(..., pin=True)` and placed by `pinplace.pin_place`: the draft's rows and columns are hard slots
(shared cells split along the drawn axis), and transistor gate side and flip, two-terminal axis and top pin, block
mirror and port sides are carried. Orientation the engine cannot draw is listed in `not_carried`. When no pitch
draws the pinned slots exactly, the soft placer seeded with them runs before the label rungs. On the 30-pair dev
probe (fixed, through the xschem gate):

| | B soft | B pinned | oracle soft | oracle pinned |
|---|---|---|---|---|
| deliverable | 30/30 | 30/30 | 30/30 | 30/30 |
| DF-X vs the draft (B) / official (oracle) | 0.757 | 0.969 | 0.735 | 0.942 |
| DF-X vs official | 0.559 | 0.633 | 0.735 | 0.942 |
| complex DF-X vs official | 0.354 | 0.513 | 0.622 | 0.954 |
| crossings / bends | 1.4 / 23.1 | 0.8 / 18.1 | 3.3 / 32.1 | 2.6 / 25.4 |

The engine now reproduces a given arrangement almost exactly (oracle pinned 0.942; +0.207, 27 wins / 0 losses).
What remains between B and the official drawing is the draft's arrangement, i.e. Claude's layout judgement, which is
what the look → fix loop, the brief and the exemplars must improve. Pin keys are workbench plan keys
(`tools.PLAN_KEYS`, `PLAN_SCHEMA`) but not part of the model-facing `draw_plan` schema (`MODEL_PLAN_SCHEMA`); the
driver draws B with `draw_plan {"from": "v<draft>"}`. On a pinned version the soft plan ops (relate, group,
order_groups, stack) are refused with a pointer to `place`, and plan ops address the drawn grid.

## 7. LLM-side changes from the layout-judgement diagnosis (LLM_SPEC.md R0-R9)

### R0 (prerequisite, a metric change, not an LLM change): DF-X version 2

Two artefacts of DF-X, measured on dev (LLM_LENSES.md, verify lens), are removed before any comparison of the R1-R9
changes. The definition below is the protocol's endpoint (EXPERIMENT_PROTOCOL.md, Endpoints), set before any val
or test read.

**Design** (`src/n2s/fidelity.py`):
- `DFX_VERSION = 2`; `score(..., version=2)` and `best_score(..., version=2)` are the defaults, and `version=1` gives
  DF-X as first frozen.
- A version-2 score also carries the version-1 score of the same drawing: `DF_X_v1`, and its net-dependent terms
  under `v1`. It is computed in full: its own twin-net completion, and in `best_score` its own best map
  (`v1.map_index`). Every record written from now on therefore holds both versions.
- Orientation: `orient_view(dev, version)` drops `CONTROL_PINS` (`{"switch": ("cp", "cn")}`) before
  `drawing.orientation_descriptor` and before the pin-role map. A switch is then compared as a two-terminal part:
  its axis, and which end is up or left, with the ends matched through the net map. Version 1, and every other
  device, is unchanged. `drawing.py` is not touched.
- label_f1: under version 2, an empty reference label set makes the term undefined (`label_f1_undefined = "no label
  nets in ref"`; tp 0, fp = drawn label nets, fn 0). As for every undefined term, DF-X is the mean of the remaining
  terms (`df_terms`).
- The terms that do not depend on the net map are the same in both versions. Mirror pairs are transistor-only, so
  they are unaffected.
- `scripts/r7/analyze7.py --dfx {2,1}` (default 2) reads either version. It refuses records that carry version 1
  only. `scripts/r7/rescore_dfx.py` re-scores saved records from their drawings and checks that the recomputed
  version 1 equals the record's value. `scripts/r7/validate_metrics.py` reports both versions, including the
  twin-transcription ceiling.

**Endpoint text** (EXPERIMENT_PROTOCOL.md):
> Primary: DF-X_all under DF-X version 2 (`n2s.fidelity.DFX_VERSION = 2`; set 2026-11-18, before any val or test
> read). [...] Version 2 differs from version 1 in two places, each a measured artefact on dev: orientation ignores
> a switch's control pins (cp, cn), and label_f1 is undefined when the reference has no label nets. Nothing else
> differs. Version 1 stays a column.

**Not done, as the spec says:** rails stay in label_f1 (dropping them: -0.007).

**Effect:** offline numbers are in DEV_LOG.md (R0 entry). LLM-direct dev_confirm90 moves 0.622 -> 0.634. Every arm
goes up (+0.007 to +0.025) and no pair goes down. Paired differences between arms move by at most 0.009. The twin
ceiling moves 0.785 -> 0.801.

### R1: exemplar-transfer candidate C (LLM-free)

A close dev exemplar's official arrangement, re-keyed to the query's devices and drawn by the engine pinned, is a
third candidate next to A (Claude's draft) and B (the draft pinned). No model call makes it. Offline numbers are in
DEV_LOG.md (R1 entry).

**Design**
- `src/n2s/transfer.py` (new). It is a clean port of the context lens's matcher and transfer
  (refine-logs/round7/llmdiag_tools/).
  - `match(cq, ce)`: the prototype's score, then a Hungarian assignment. The score is a base term plus 0.6 times a
    similarity-flooding neighbourhood term over 4 rounds. The base term has:
    - kind 1.0 / class 0.5;
    - WL agreement at rounds 1-3 (0.6 / 0.9 / 1.2);
    - Jaccard of the (pin role, net class) multisets;
    - Jaccard of the recognised structural roles;
    - names: exact name 0.4, name-number rank up to 0.2.
  - On the 90 dev_confirm90 top exemplars it gives the prototype's device map on 89/90. The 90th is a floating-point
    tie at sim 0.29.
- Ties among symmetric devices (`_coherent`, new). A swap of two assignments, or a move to a free exemplar device
  of the same kind, counts as a tie when it leaves the name-free structural score unchanged (within 1e-6 relative).
  Among ties:
  - The swap is kept when it raises the coherence with the query's own structure. Coherence counts:
    - each query adjacency (devices sharing a non-rail net) whose images are adjacent in the exemplar, weight 1;
    - each query pair whose images are one pair of the exemplar, weight 2. Pairs are `recognize`'s symmetric,
      differential and cross-coupled pairs.
  - Where coherence ties, the swap is kept when it raises the name terms.
  - A structural difference is never overridden.
  - The result: each symmetric half stays on one side, and each of the query's pairs lands on one exemplar pair,
    so it is drawn mirrored where the exemplar is (test: a fully differential stage whose exemplar numbers its
    loads against its inputs).
- `net_map`: a majority vote of the matched pins. MOS d/s and passive ends are read straight or crossed, whichever
  agrees better with the rail and port classes.
- `transfer_plan`:
  - Reads `plan_from_drawing(exemplar official, exemplar circuit, pin=True)` and re-keys rows, cols, orient, axis,
    flip_h, xy and not_carried through the device map. flip_v is dropped when the transistor kinds differ.
  - `first` is re-bound through the net map. label_nets and port_side go through the net map; rails are left out
    and port sides are kept only for the query's ports.
  - Unmatched query devices get no slot, and pinned placement puts them next to their neighbours.
- `exemplar_transfer(session)`: the gate.
  - Uses the top exemplar from `topo_sim.exemplars(session, 1)`. The query's family and its near duplicates
    (sim >= 0.99) are excluded, and val / test pairs are never used. An exemplar sharing the query's family raises.
  - The gate passes when sim >= `C_MIN_SIM` = 0.6 and match coverage (matched / query devices) >= `C_MIN_COVERAGE`
    = 0.5.
  - `load_exemplar` refuses any pair that is not dev with an exact reference.
- `drivers.exemplar_candidate(wb, rec)`: draws C as a driver-level step, like `import_sch`.
  - Actor 'exemplar', tag 'exemplarC'. Provenance is tool draw_plan with `from` = "exemplar <id> (sim, coverage)".
  - It spends no drawing action of the budget.
  - It records `exemplar_c`: exemplar id, sim, coverage, the gate and why it failed, the device map, the match
    statistics, the plan's dropped items, the version, its pin report and its time.
- `run_draft`:
  - The arms in `C_ARMS` draw C: llm_draft, llm_draft_loop, draft_random_fix.
  - C is drawn after A, B and the llm_draft checkpoint. A and B keep their version numbers, so the saved replies
    replay; the probe30 A and B are byte-identical to the pilot's on 30/30.
  - Both policies (`C_POLICIES`, below) pick among {A, B, C} and are recorded in `selection_c`, and in
    selection.jsonl as `draft_ABC_<policy>`.
  - llm_draft still delivers the A / B choice (its own `n_candidates` stays 2). Its record derives two arms:
    `llm_draft+C` (prefer_c) and `llm_draft+C_learned` (learned).
  - The loop arms work on the arm's policy choice. Their final selection under prefer_c, with C deliverable, is the
    best-scored version of C's lineage (`select_policy`, `lineage`).
  - Knobs:
    - `-nocopy`: no C. The arm is exactly as before R1: same versions and shas, tested.
    - `-copylearned`: the loop arms use the learned policy.
  - `-norealise` keeps C. C is an exemplar drawn by the engine, not a re-realisation of the draft.
- `exemplar_copy` (new LLM-free arm, `run_exemplar_copy`): C when the gate passes and C is deliverable, else the
  rules engine (an empty plan). It gives C's own share apart from Claude's.
- `scripts/r7/run_studio.py`:
  - Writes the derived arms of llm_draft and llm_draft_loop (`drivers.derived_arms`), with o2 over A, B and C.
  - Adds `exemplar_c`, `selection_c` and `delivered_from` to the records.
- `scripts/r7/exemplar_c_offline.py`: C at any similarity, for the threshold sensitivity. With `--prototype` it also
  draws the matcher without its coherence step.
- `scripts/r7/analyze_c.py`: the tables in DEV_LOG.

**Policy texts** (`drivers.C_POLICIES`):
> prefer_c: candidate C when it exists and is deliverable, else the A / B choice (learned, or fixed under -nosel);
> after look -> fix, the best-scored version of C's lineage when C is deliverable.
> learned: the learned selection score over every deliverable candidate (A, B, C; after look -> fix, every
> deliverable version).

The arms' default is `C_POLICY = "prefer_c"`, the spec's rule. It is a lead decision after the numbers below.

**Hold-out:**
- Exemplars are dev official drawings of other families, as for the draft's exemplar context.
- The threshold 0.6 was chosen by the lens on these same 90 pairs. It is not re-tuned here; the sensitivity is
  reported, and the threshold is confirmed on val before test.

**What the offline numbers say** (DEV_LOG R1):
1. **On Claude's no-context drafts, the spec's +0.03 holds.** These are LLM-direct's, replayed byte-identically
   through the draft arm.
   - The gated rule (C, else claude_pin) gives +0.034 [+0.009, +0.063] over claude_pin over 90 pairs. Version 1
     reproduces the lens exactly: 0.640 -> 0.674.
   - Version 2 also holds (0.654 -> 0.688).
2. **The gain is AnalogGenie style.**
   - AnalogGenie -> AnalogGenie: +0.116, 18 W / 9 L, n=27.
   - The other 14 C pairs are mixed: analogretriever -> analogretriever +0.064 (3 W / 4 L, n=8), amsnet -3/3 lost.
   - By type: power, reference_bias, data_converter and filter gain; amplifier (-0.030, 2 W / 6 L) and logic
     (-0.060) lose.
3. **On the pilot's drafts with context (probe30), neither policy gains.** These drafts had the brief, the hints
   and 3 exemplars.
   - prefer_c gives -0.007 [-0.053, +0.043] (8 W / 13 L); learned gives +0.006 [-0.005, +0.022].
   - On the 21 C pairs, the context drafts are already better than C: A 0.651, B 0.668, C 0.644.
   - Without context on the same pairs: claude_pin 0.627.
   - C adds oracle headroom (+0.035, o2 over A, B, C vs A, B), but the learned score picks C in only 3 of the 21
     pairs, and prefer_c loses on amplifiers and analogretriever.
4. **C is the least readable candidate** (41 C pairs): crossings 1.63 vs 0.20 (A) and 0.51 (B), bends 26.6 vs 11.2
   and 16.9, util 0.07 vs 0.16 and 0.08. That is why the learned score rarely picks C.
5. **The LLM-free arm `exemplar_copy` is far below Claude** (0.591 vs claude_pin 0.654). C on its own is not a
   method; its value is as a candidate next to Claude's.

### R2: mirror symmetric neighbours (reference-free rule, the B' post-pass, H3.7 text)

Same-kind transistors that stand side by side in one row are drawn as mirror images, facing by what they share.
One function decides this for every use, without any official drawing. Offline numbers are in DEV_LOG.md (R2 / R4
entry).

**Design**
- `src/n2s/studio/arrangecheck.py` (new; shared with R3).
  - `neighbour_pairs(drawing, circuit)`: every neighbour pair, measured as the lens measured its evidence.
    - The device pitch is the median nearest-neighbour distance of all device centres.
    - Per transistor kind (nmos, pmos, npn, pnp), devices are clustered into rows by centre y (single linkage, tie
      0.35 pitch, as DF-X).
    - Within a row, consecutive devices of that kind that are more than 0.35 pitch apart are neighbours. A device
      of another kind between them does not break the pair.
    - A transistor drawn sideways (channel horizontal) is left out: it has no gate side, and the pinned plan leaves
      its orientation to the engine.
  - `relation(a, b)`, from the circuit's nets (the drawn pins only without a circuit). Rails are supply / ground
    names plus nets the drawing marks with a power or ground symbol.

    | relation | what the two share | rule |
    |---|---|---|
    | gate+channel | one control net that is not a rail, and any channel net | gates face each other (inward) |
    | gate | one control net that is not a rail, no channel net | inward |
    | cross_coupled | each control net is the other's drain / collector | inward |
    | channel | a non-rail net on the same channel role (source-source or drain-drain), no shared gate | gates face outward |
    | series | a non-rail net joining one's drain to the other's source only | none |
    | rail | only rails on the channel | none (official outward 42%) |
    | none | nothing | none |

    Two refinements over the lens's classification: cross-coupled pairs are their own relation (the lens filed
    them under shared channel, which would turn a latch outward; dev-wide they face inward 91%, n=98), and a gate
    tied to a rail is not a shared gate. On the 90 dev_confirm90 official drawings the counts reproduce the lens:
    gate+channel inward 127/173 (lens 130/180), gate only 40/63 (40/66), shared channel outward 110/149
    (112/162), rail-only outward 56/143 (56/145).
  - `sym_report(drawing, circuit)` returns the pairs, the findings (breaking pairs with the flip) and the conflicts.
    `sym_neighbours` returns the findings only.
    - A finding is a ruled pair whose drawn facing (inward / outward / same side) differs from the rule's. It
      carries `flip` (the devices whose gate side changes) and `orient` (the gate side each gets). A same-side pair
      needs one flip, a pair facing the wrong way needs two.
    - Conflicts: a device has one gate side. Pairs the drawing already satisfies fix their devices' sides first.
      Breaking pairs are then taken in rule order (gate+channel, cross_coupled, channel, gate; then top to bottom,
      left to right). A pair whose wanted sides contradict a side already fixed is reported in `conflicts` and never
      flipped. The typical case is a row of three or more devices on one bias line, where consecutive inward pairs
      cannot all hold.
  - `mirror_plan(plan, findings)`: a copy of the plan with `orient[dev]['gate']` set for each flipped device;
    `flip_v` is kept.
  - `finding_text(finding, conventions)`: the R3 message (`mirror_same_side`), with the dev rate of the pair's
    relation. Two real findings on probe30 B drawings:
    > XMP11 and XMP10 share gate net VB1 and source/drain net VDD and stand side by side in row 0, both gates left;
    > designers draw such a pair as mirror images with the gates facing each other (72% of 2193 dev cases): flip
    > XMP11 (orient XMP11 gate R).

    > XMs2 and XM3 share source/drain net n1 (not a rail) and stand side by side in row 0, both gates left;
    > designers draw such a pair as mirror images with the gates facing outward (72% of 1306 dev cases): flip XM3
    > (orient XM3 gate R).
- **B' in the draft arms** (`drivers.mirror_candidate`, `run_draft`).
  - After candidate B is drawn, `sym_report` runs on B's read-back drawing. With a finding, B's pinned plan gets the
    gate sides (`mirror_plan`) and the engine draws B' as a child of B.
  - B' is a driver-level step like C: actor 'framework', provenance tool draw_plan with `from` = "v<B> + mirror
    post-pass ...". It makes no model call and spends no drawing action of the budget.
  - `MIRROR_POLICY = "replace"`: B' replaces B when it is deliverable. The unmirrored B stays recorded as
    `draft.B_unmirrored`, and `draft.mirror` records the findings, the conflicts, the gate sides set and the
    version. Selection, the checkpoints (draft_plan_only), o2 and C's policies then see B' as B.
  - Why replace, not a third candidate: offline both policies select equally (dev90 with R4 +0.0039 vs +0.0044;
    probe30 +0.0045 both), so the simpler one. The learned score prefers the unmirrored B when it is offered (it is
    more readable), which is why the extra-candidate policy picks B' only 4 times in 90.
  - Knob `-nomirror`: B exactly as before R2 (same versions and shas, tested). It is refused for draft_only and
    with -norealise, which draw no B.
  - run_studio records `B_unmirrored` and `mirror` in the draft summary.
- **Learned conventions** (`scripts/r7/learn_conventions.py`, dev-wide, hold-out families excluded as for every
  other key; `learned_conventions.json` regenerated with `--no-index`: every old key is byte-identical, the
  exemplar index is untouched):

  | key | k / n | rate |
  |---|---|---|
  | rates.sym_inward@shared_gate (gate+channel or gate) | 1989 / 2941 | 0.676 |
  | rates.sym_inward@gate_channel | 1570 / 2193 | 0.716 |
  | rates.sym_inward@gate_only | 419 / 748 | 0.560 |
  | rates.sym_inward@cross_coupled | 89 / 98 | 0.908 |
  | rates.sym_outward@shared_channel | 939 / 1306 | 0.719 |
  | rates.sym_outward@rail_only (no rule) | 652 / 1551 | 0.420 |
  | rates.sym_mirrored@shared_gate | 2345 / 2941 | 0.797 |
  | rates.sym_mirrored@shared_channel | 983 / 1306 | 0.753 |
  | rates.sym_mirrored@rail_only | 831 / 1551 | 0.536 |

  Plus categorical `sym_facing@<relation>` (inward / outward / same counts per relation).

**H3.7 text for the R6 batch** (not in house_rules.md yet; it goes after H3.6 with the R6 batch):
> - H3.7 Mirror symmetric neighbours. Two transistors of the same kind that stand side by side in one row and are
>   symmetric in the circuit are drawn as mirror images, not both with the gate on the same side (dev drawings
>   mirror {{pct:rates.sym_mirrored@shared_gate}} of such pairs on one gate net and
>   {{pct:rates.sym_mirrored@shared_channel}} on one source or drain net). Which way they face follows what they
>   share: a common gate net (a mirror, two devices on one bias line) - gates face each other
>   ({{pct:rates.sym_inward@shared_gate}}; a cross-coupled pair too, {{pct:rates.sym_inward@cross_coupled}}); a
>   common non-rail source or drain net (a differential pair, two devices on one output node) - gates face outward
>   ({{pct:rates.sym_outward@shared_channel}}). Two devices that share only a rail have no preferred facing
>   (outward {{pct:rates.sym_outward@rail_only}}): decide by where their gate nets go (H2.2).

Rendered today: mirrored 80% / 75%; inward 68%, cross-coupled 91%; outward 72%; rail-only outward 42%. The spec's
draft said "never"; the measured mirrored rates (75-80%) do not support "never", so the text says "not". The
house rules are shared with LLM-direct (byte-identical request), so the text goes in only with the R6 batch and a
new rules_sha.

**What the offline numbers say** (DEV_LOG R2 / R4):
1. **B' gives what the spec expected for B, and only through pair_recall.** On LLM-direct's 90 drafts, B' - B is
   +0.0067 [+0.0029, +0.0111] (23 W / 8 L); the spec expected +0.007 to +0.009. The whole gain is pair_recall
   (+0.108). orient_inv does not move (-0.0006): the rule's facing is right about as often as wrong on the flipped
   pairs, so the gain is the mirroring itself, which DF-X counts in pair_recall regardless of facing.
2. **The rule's facing is wrong vs the official drawing in about half the flipped pairs**, more than the spec's
   30%. Of the 170 flagged pairs (dev90), the official draws 102 mirrored (60%), 72 with the rule's facing (53% of
   the 136 the official draws as one row pair); gate-only pairs are the weakest (9/24 row pairs right). Over every
   ruled pair (424), the official agrees with the rule in 68% of row pairs: the pairs Claude draws against the rule
   are exactly where the official is mixed. So the rule is a good mechanical default for DF-X and a weak finding
   to quote as a convention; as a look -> fix finding it must stay overrulable (R3), never a gate.
3. **B' costs some readability** (crossings 0.80 -> 1.00, bends 17.6 -> 18.4 over 88 B pairs): gate pins that
   change side change the routes.
4. **In llm_draft B' matters little**, because the learned score picks A in 72 of 90 pairs: +0.0014 [+0.0000,
   +0.0030] alone, +0.0039 [+0.0011, +0.0071] with R4.

5. **Integration check:** the probe30 pilot drafts replayed through `run_draft` at 52857819 (read-only replay cache,
   36 calls, all cached, 0 misses) deliver, on 30/30 pairs, the same B file as the offline B' + R4. B' replaced B
   on the same 14 pairs.

**Decisions for the lead:**
- Keep the gate-only relation in the mechanical rule, or drop it from the rule set. It adds pairs the official
  mirrors 18 of 27 times, but its facing is right in only 9 of 24 row pairs.
- Exclude shared clock gates from the shared-gate relations. Two clocked switches on one clock net are not a
  mirror: such pairs were flagged 10 times on dev90 and the official faced none of them as the rule asks. Not
  changed here, since that would be tuning on the evaluation pairs; it would need confirming on val.
- Whether H3.7 quotes the shared-gate rate as one figure (68%) or splits it into gate+channel 72% / gate only 56%.

### R3: arrangement findings for look -> fix, the draft repair and selection

The drawing checker's findings (drawcheck) cover overlaps, collisions and wire geometry only; nothing told Claude, or
the selection score, that an arrangement departs from how designers draw. R3 adds reference-free arrangement
findings: they read the version's drawing, its circuit, the learned conventions and the hold-out prior, never an
official drawing. Offline numbers are in DEV_LOG.md (R3 entry).

**Design**
- `src/n2s/studio/arrangecheck.py` (R2's module), `findings(drawing, circuit, prior / pred, conv, mode)`. Each
  finding has an id (`a<k>`), a code, a severity (`must_fix` or `check`), its devices, a box (the devices' pins and
  boxes), a message, `evidence` (what it rests on) and `ops` (suggested operations, possibly none). In order:

  | code | what | rule |
  |---|---|---|
  | label_only_device | devices that share a non-rail net with another device but reach every other device only through net labels (`label_only`: pins of one non-rail net on one wire tree join devices; rails, i.e. supply / ground names and nets drawn with power / ground markers, never do) | listed whenever there is one; more than half of the wireable devices (`LABEL_ONLY_MUST_FIX` 0.5) is the must-fix |
  | mirror_same_side | R2's `sym_report` findings | as R2 |
  | prior_conflict | relations the hold-out prior predicts with p >= 0.85 (`PRIOR_MIN_P`) that the drawing breaks, read as the prior's training labels (pitch-normalised centres, tie 0.35 pitch); left / right mirror-free: when the drawing's x relations, mirrored, agree with the prior's argmax on more pairs, the prior's x relations are mirrored before comparing | worded as a check with the prior's own rationale (brief `_rel_why`) |
  | strip | the aspect (device-centre box in pitches, +1 pitch each side, W / H; the lens's measure) above the dev official p90 of the drawing's size class | size classes by device count, the benchmark's tiers: <= 10 simple, 11-25 medium, more complex |

- The suggested operations follow what can act on the version (`plan_mode`, which asks n2s.studio.ops.plan_base):

  | mode | when | mirror_same_side | prior_conflict | label_only_device |
  |---|---|---|---|---|
  | pinned | plan ops redraw a pinned engine plan (B, B', C) | `orient {dev, gate}` | `place {dev, row, col}` in the drawn grid (the plan's realised slots); a pinned plan refuses `relate`, so the finding never suggests it. Above / left of a device in row / column 0: the other device moves after it | `wire_net` per label net of those devices |
  | engine | plan ops redraw an engine plan | `orient` | `relate {a, rel, b}` | `wire_net` |
  | draft | plan ops are refused (a draft A, an import) or not allowed (-norealise) | the editor's `flip {dev}` | the editor's `move {dev, dx, dy}`: one device pitch above / below / beside the other, on the 10-unit grid | none (the draft repair handles it) |

  A test applies the suggested `orient` and `place` to a pinned B with the real operations module: both apply, the
  version is deliverable, the gate side is drawn as asked and the placed device stands above the other; `relate` on
  the same B is refused.
- **Look -> fix** (`drivers.look_arrangement`, `_look_fix`). Each round shows the version's findings in the request,
  before "# Your task", at most 6 of each kind (must-fix first; prior conflicts by p), with the operations that can
  act on the version (`ARRANGEMENT_OPS[mode]`). Without findings the section is empty and the request is the one
  before R3. Every round records the findings it showed (`rounds[k].arrangement`: mode, summary, ids, codes, devices,
  ops) and how many of its operations were applied (`n_applied`; `n_look_ops_applied` per run). The same applies to
  llm_loop (the prior-plan arm), whose versions are engine plans.
- **Draft repair** (`run_draft`, and LLM-direct, `llm_direct7.run`, changed the same way). A draft whose label-only
  share is above 0.5 is sent back while a repair round is left, deliverable or not. A deliverable one gets
  `LABEL_ONLY_REPAIR` (below); a failing one carries the finding in its gate feedback under `"arrangement"`. It
  stays a deliverable version (not a gate failure: the engine's all-label rungs must stay deliverable): with no
  round left, the last deliverable draft is A, as before. A test checks that both arms send the same repair request
  (the same replay-cache fingerprint).
- **Selection** (`drivers.score_version`): two new parts, recorded with the findings' summary (`arrangement`) in every
  score.
  - `label_only` = -`LABEL_ONLY_PENALTY` (4) for a must-fix drawing, else 0 (weight 1).
  - `arrangement` = -(mirror findings / ruled neighbour pairs + prior conflicts / confident prior relations + 1 for
    a strip), in [-3, 0], weight `W_ARRANGEMENT` = 4 from the calibration below. Without a prior (-noprior) the
    prior share is 0.
- **Matched control** (`drivers.random_fix`). draft_random_fix now applies random operations that can act on its base
  (on a draft: editor operations flip, move, swap, align, move_label; on a pinned plan: no relate or stack) until as
  many are APPLIED as the loop applied (`n_look_ops_applied`; run_studio matches that count, and the operations asked
  for on records before R3), in at most 3 apply_ops calls, each from the newest version. Before, it drew plan
  operations only: on the pilot's draft bases (24 of 30 loops worked on A) every one of them was refused, so the
  control applied nothing while the loop applied its editor operations.
- **Knob** `-nocheck`: no arrangement section in the look request and no label-only repair (both as before R3). The
  selection score keeps its parts (it is every arm's score).
- **Learned conventions** (`scripts/r7/learn_conventions.py`, dev-wide, hold-out families excluded; regenerated with
  `--no-index`, every old key identical):

  | key | n | p50 | p90 | max |
  |---|---|---|---|---|
  | distributions.aspect@simple | 1673 | 1.19 | 2.28 | 5.98 |
  | distributions.aspect@medium | 541 | 1.52 | 2.79 | 4.52 |
  | distributions.aspect@complex | 178 | 1.84 | 3.67 | 4.83 |
  | distributions.label_only_share | 2391 | 0.0 | 0.0 | 0.571 (mean 0.0017) |
  | rates.label_only_over_half | 1 / 2391 | | | (ar-321: 4 of its 7 devices, two controlled sources and two voltage sources, are joined by labels) |

**Final texts** (prompts.py, llm_direct7.py)

`LOOK_ARRANGEMENT` (LOOK_REQUEST's `{arrangement}`, before "# Your task"):
> # Arrangement checks
> {findings}
> These compare your arrangement with how designers draw such circuits (measured on official dev drawings). They are
> not errors in the file; each marks a place where the drawing departs from the usual convention. Fix them first,
> with the operation each one suggests or another that removes it ({ops}), unless the circuit gives a reason to keep
> your choice; give that reason in "notes". A MUST FIX finding is not a matter of style: fix it. Presentation
> problems (text collisions, overlaps) come after.

`ARRANGEMENT_OPS`:
> pinned: plan operations orient, mirror_pair, place and wire_net on this version's pinned plan, where relate, group,
> order_groups and stack are refused; or editor operations flip and move
> engine: plan operations orient, mirror_pair, relate, group, order_groups and wire_net; or editor operations flip and
> move
> draft: editor operations flip, move and swap; plan operations cannot redraw this version, which the engine did not
> draw

`LABEL_ONLY_REPAIR` (= prompts.DRAFT_LABEL_ONLY):
> The file was saved, reopened and netlisted by xschem. It matches the netlist, but it is not yet a schematic:
> {feedback}
> The picture shows what the file contains. Draw the signal nets as wires and return the complete corrected file.

Finding lines, real examples (probe30 pilot candidates):
> a1 [label_only_device MUST FIX] devices=CF1,Cm1,... box=(0,0,3640,660) 43 of 43 devices (CF1, Cm1, Cm2, R1, RF1,
> RF2, XM11, XM12, ...) reach every other device only through net labels (official dev drawings: 0.2% of such devices
> on average, more than half in 1 of 2391 drawings); draw their signal nets as wires (H6.4). That is more than 50% of
> the devices: the drawing is not yet a schematic; fix this before anything else.

> a2 [mirror_same_side] devices=XMC1,XMR1 box=(60,340,300,400) XMC1 and XMR1 share gate net VOUTM and source/drain
> net n4 and stand side by side in row 3, gates facing outward; designers draw such a pair as mirror images with the
> gates facing each other (72% of 2193 dev cases): flip XMC1 and XMR1 (editor op flip XMC1, editor op flip XMR1).

> a1 [prior_conflict] devices=R1,XQ3 box=(600,360,767,700) Check R1 against XQ3: it is drawn right of XQ3, the layout
> prior learned from official dev drawings puts it left of XQ3 (p = 0.90: linked through a common neighbour); move it
> unless the circuit says otherwise: place {dev R1, row 2, col 2}.

> a52 [strip] devices=XM34,... box=(0,0,3640,660) The drawing is 4.8 times as wide as tall (dev complex drawings:
> median 1.8, 90% at most 3.7): fold it into two bands; move the later stages into a second band below the first
> (move).

H6.4 for the R6 batch (house_rules.md untouched; it is shared with LLM-direct): append
> A drawing in which more than half of the devices reach the others only through labels is sent back to be redrawn.

The spec's text said "fails the gate"; it is a repair round and a selection penalty instead, so the engine's
all-label rungs stay deliverable.

**Not done**
- The `show` tool (the API and Claude Code agents) does not list the findings; only the fixed driver's look request
  does. The tool-calling arms are not part of the R3 measurement, and tools.py is shared with the readability branch.

**What the offline numbers say** (DEV_LOG R3; no model call)
1. **The must-fix is clean.** label_only_device > 0.5 fires on LLM-direct's 4 label grids (ag-2456, ag-2460,
   ag-2533, i2n-1347) and on 0 of the 90 official drawings (1 of 2391 dev-wide). In the pilot's context drafts only
   ag-2456 is still a grid. The repair costs one call on those pairs, in both drafting arms; if it does not help, the
   selection term sends the pick to the wired B (dev90 +0.0025, 2 pairs).
2. **Mirror findings carry the measurable value.** Applying every one to Claude's drafts would give +0.0082 [+0.0046,
   +0.0126] on dev90 (complex +0.019; pilot drafts +0.0086), almost all pair_recall. Through the selection term
   (w = 4) llm_draft gains +0.0098 [+0.0021, +0.0195] on the pilot (5 W / 0 L; the replay through run_draft gives the
   same 0.6819) and +0.0057 [+0.0021, +0.0101] on LLM-direct's dev90 sets, by picking B' where A has mirror findings.
   The official drawings break the rule too (25 of 90 flagged; 14.6% of their ruled pairs against Claude's 40.5%), and
   its facing is right in about half the flagged pairs (R2), so the gain is mostly the metric's reward for mirroring.
3. **Prior conflicts are many and only moderately right.** Claude's drafts break 9.6% of the hold-out prior's
   confident relations, the official drawings 6.8% (47 of 90 flagged); on Claude's conflicts the official takes the
   prior's side in 70% (y 76%, x 56%; pilot context drafts 79%). Complex drafts get about 15 each: the request shows
   the 6 with the highest p. In selection they never change a pick (B keeps A's positions).
4. **Strip is weak.** 13% of the official drawings are flagged, 6 of the 17 flagged drafts have an official drawing
   as wide, and its selection effect is noise.
5. **Mirror findings on C are bad advice**: applied, they lose (-0.0036 pilot, -0.0012 dev90; orient_inv -0.015),
   because C copies an official exemplar's facing.
6. **Cost**: the selection term picks B' more often, which is less readable (dev90 A / B picks: crossings 0.50 ->
   1.08, bends 12.6 -> 17.1; official 1.80 / 11.2). The old look -> fix, shown none of these findings, resolved 4 of
   93 mirror findings and 9 of 258 prior conflicts on the pilot bases: the baseline for the live mechanism measure.

**Decisions for the lead**
- The selection weight: w = 4 (chosen) moves llm_draft's picks from A to B' on 5 of 30 pilot pairs and 19 of 90
  dev90 pairs, for +0.006 to +0.010 DF-X and a readability cost. w = 0 keeps the arrangement summary recorded but
  out of the score; a larger w gains more on A / B (pilot +0.014 at 8) and loses on A / B / C.
- Drop strip from the term (its effect is noise) and keep it only as a look finding.
- Do not show mirror findings on C (the exemplar copy), or show them as weaker checks.
- The live run: llm_draft_loop with the checks against draft_random_fix (now matched on applied operations) and
  llm_draft_loop-nocheck, probe30 first; mechanism = the share of shown findings resolved per kind, against the
  pre-R3 rates above; cost = calls per pair (one more on label-only drafts).

### R4: no anonymous internal nets as labels in the pinned plan

**Design**
- `src/n2s/studio/draft.py` `plan_from_drawing`: label_nets now drops nets of brief `net_class` 'internal'
  (auto-named: `net7`, `n12`, `x3` ...; `recognize._INTERNAL`) as it drops rails. One line region; the readability
  branch's edits elsewhere in the function are untouched.
- The engine therefore wires them in B, B' and C (C reads the exemplar's official drawing through the same
  function). It also reaches oracle_pin, which applies the same function to the query's official drawing: on
  dev_confirm90 the official labels internal nets in 2 drawings (ag-2560: n1, n3; ag-2580: n3), so oracle_pin
  changes on at most those 2 pairs. The oracle stays "B, had Claude drawn the official drawing".
- No knob: the offline script rebuilds the pre-R4 label list for its B.

**What the offline numbers say** (DEV_LOG R2 / R4):
1. B + R4 - B: +0.0037 [+0.0017, +0.0062] (16 W / 2 L; spec +0.004), all from label_f1 (+0.035). It changes 21
   of 90 pairs (89 internal nets wired), almost all complex.
2. The cost is readability: crossings 0.80 -> 1.22, bends 17.6 -> 21.8 (complex: crossings 1.14 -> 2.31, bends 24.7
   -> 37.1). The four label grids become wired schematics. For scale, the official drawings of these 90 pairs have
   1.80 crossings and 11.2 bends (complex 3.27 / 18.9), so crossings stay at the official level while bends rise
   well above it.
3. C changes on 2 of 41 gated pairs (ag-2560 -0.020, ag-2580 -0.013).
4. B' + R4 - B: +0.0103 [+0.0054, +0.0160] (29 W / 6 L) on dev90; +0.0124 [+0.0009, +0.0254] on probe30.

### R5: what the draft is shown (brief, hints, exemplars), redirected by the live knob ablations

The live knob ablations of the draft (DEV_LOG R5 part 1; dev_probe30, one live draft per pair and arm) gave, against
draft_only (DF-X v2): -nobrief +0.034 [+0.005, +0.062] (19 W / 5 T / 6 L; simple +0.066, medium +0.039, complex
-0.003), -noex -0.032 [-0.076, +0.006], -noprior -0.003 [-0.031, +0.026], -norules -0.037 [-0.066, -0.008]. The
project rule: a component whose removal leaves the result unchanged or better is badly designed and is redesigned
so that it helps, not kept and not grown. So: the brief is redesigned from a diagnosis of why it hurt, the hints
(neutral) are pruned, the exemplars (they help) are sharpened, the house rules (they help) stay. Each old form stays
reproducible under a knob (-briefv1, -hintsv1, -exv1); -nobrief, -noprior and -noex stay.

#### Why the brief hurt (diagnosis; DEV_LOG R5 part 2)

**Method.** `n2s.studio.briefclaims` turns every statement of the version-1 brief that implies something about the
drawing into a claim with a reference-free test (rows and columns at 0.35 pitch, as learn_conventions): a structure
and the arrangement its house rule asks for (diff pair level and mirrored, tail on the rail side and centred, mirror
in one row with the reference at an end, cascode in its device's column, bias leg outside its users, ...), a signal
path read left to right, a feedback element outside the forward path, a branch line read as a column, the stack-level
line read as rows (and its order as top-to-bottom), "draw it like a rail" for a rail-like net, a high fan-out net or
a "bias line" read as a label candidate, the port-direction hypotheses (input left, output right) and the
circuit-function hypotheses (checked against the benchmark's type label). The same claims are checked on the
official drawing and on every arm's draft (probe30), and dev-wide on the official drawings (learn_conventions:
rates brief_<kind>_<test>[@qualifier], hold-out families excluded, 2392 drawings). The brief is rebuilt exactly
(30 / 30 pairs equal the saved request text).

**Finding 1 - the stack-level line is read as rows, and designers do not draw it that way.** The brief ends its
paths with "stack levels, top first (channel stacking; L0 = supply side): L0: ... | L1: ...". Dev-wide, two devices
of one level share a row in only 36% of 48,105 device pairs (2147 drawings); on the probe's official drawings 41%.
Every draft that saw the brief together with the house rules put same-level devices in one row far more often:
draft_only 0.70, -noprior 0.67, -noex 0.63, against 0.56 for -nobrief and LLM-direct (no brief). (With the brief but
without the house rules, -norules, 0.57: the pull needs both, plausibly H1.4's "current flows down" read through the
explicit level list.) Per pair, how much more the brief draft did it than the nobrief draft predicts the row loss:
Spearman 0.47 (p 0.012, n=28) against the row_ari difference, 0.08 against DF-X. In 9 of the 19 pairs the brief lost,
the brief draft followed the level rows where the official drawing and the nobrief draft do not (ag-972, the largest
difference +0.288: rows {M5}, {M3, M6}, {M1, M4}, {M2} exactly as listed, the official and the nobrief draft
staggered; ar-6206, i2n-1733, amsnet-642, i2n-1732, ag-1546, ag-2456, ag-1211, ag-1324). The level order (a lower
level above) holds in 74.5% dev-wide, but H1.4 already states the measured rule for connected pairs (93%).

**Finding 2 - several statements have low precision as drawing guidance** (dev-wide rate of the implied drawing):

| statement (version 1) | implied drawing | dev rate (n) | draft with brief / without / official (probe) |
|---|---|---|---|
| stack levels L0 / L1 / ... | one row per level | **36%** (48,105 pairs) | 0.70 / 0.56 / 0.41 |
| stack levels | lower level above | 74.5% (89,147) | 0.88 / 0.81 / 0.73 |
| branch: VDD - M5 - n2 - M3 - ... | one column (per step) | **54%** (9,078 steps) | 0.54 / 0.57 / 0.51 |
| H "net X acts as a supply rail ...; draw it like a rail" | drawn in pieces like a rail | **25%** (131) | 1.00 / 0.71 / 0.29 (7 nets) |
| high fan-out nets: ... | (a label candidate) | labelled **24%** (4,483) | 0.62 / 0.58 / 0.39 |
| H "net n12 is a bias line" (auto-named nets only) | (a label, H6.2) | labelled **0%** (683) | 0.29 / 0.29 / 0.00 |
| H "port X is probably an input / output" | input left / output right | **41% / 45%** (804 / 458) | 0.32 / 0.26 / 0.47 |
| feedback: X gate on n (depth) acts on m | outside the forward path (H5.2) | **37%** (414) | 0.35 / 0.40 / 0.50 |
| signal: in -[M1 g>d]-> ... -> out | left to right (per step) | 83% (2,847 steps) | 0.84 / 0.79 / 0.84 |
| diff_pair high / medium / low | level and mirrored (H3.1) | 94% / 75% / 76% (317 / 429 / 121) | 0.68 / 0.61 / 0.71 |
| tail high / medium | rail side (H3.3) | 97% / 67% (615 / 220) | |
| tail high / medium | centred (H3.3) | 85% / **39%** | 0.37 / 0.39 / 0.55 |
| mirror, one output, high / medium | one row (H4.1) | 79% / 96% (223 / 500) | |
| mirror, several outputs, high / medium | one row (H4.1) | 63% / 92% (106 / 134) | |
| mirror, several outputs, high / medium | reference at an end (H4.1) | **57% / 26%** | 0.97 / 0.94 / 0.79 (all mirrors) |
| mirror_load | one row (H3.5) | 91% (417) | 0.86 / 0.95 / 1.00 |
| cascode, series node / shared node | one column (H3.6) | 68% / 56% (771 / 919) | 0.64 / 0.64 / 0.57 |
| bias_branch | diode outside its users (H4.2) | 78% (1,380) | 0.84 / 0.81 / 0.69 |
| cross_coupled / inverter / load / cm_sense | level and mirrored / stacked / level / level | 89% / 92% / 92% / 97% | |

**Finding 3 - recognition errors** (no ground truth for structure identity; the measurable parts): the
circuit-function hypotheses agree with the benchmark's type label in 71% (1,694), but RF / LC in 50% (236; e.g.
ag-1446, a charge-pump power circuit with one inductor, is called "LNA, oscillator or tuned stage"), "current mirror /
bias network" in 43% (254) and "logic / inverter chain" in 30% (23); amplifier 84%, small-signal 90%, switched-
capacitor 88%, bandgap 73%, LDO 81%, feedback divider 98%. "Probably an input" ports (class other, drives gates only:
mostly control and bias voltages) are on the left in 41%. A rail-like net (VIN of an LDO: the supply of the pass
device) is right as electrical topology and wrong as a drawing cue (drawn as a rail in 25%). Medium-confidence
pairs and tails are drawn as their rule says only 75% / 39-67% of the time: about one in four medium "pairs" is not
drawn as a pair.

**Finding 4 - length is not the cause, duplication is.** The brief is 10.1% of the request on simple circuits (1.9k
of 18.0k characters), 13.5% on medium (4.0k of 29.1k), 16.0% on complex (6.1k of 38.2k). It hurts most where it is
shortest (simple +0.066 without it) and not at all where it is longest (complex -0.003). Its device list repeats the
netlist given in the same request (348 / 1,190 / 1,494 characters per tier: 19-30% of the brief).

**Finding 5 - what the brief does right.** In 5 of the 6 pairs the brief won (ag-2455 -0.176, ar-2393, ag-2334,
ag-2460, i2n-1347), the nobrief draft broke structures that the brief draft and the official drawing share: high-
confidence tails centred (ag-2460, ag-2334; among the wins ag-2533 too, while in ag-2484 it is the other way round),
mirror loads in one row (ag-2460), cascodes in their column (ar-2393, i2n-1347, ag-2455), feedback elements outside
the path (i2n-1347, ag-2455), a medium pair and its tail (ag-2455). Across arms the diff pairs are drawn as pairs more often with the brief (0.68 / 0.64 / 0.64 with
it, 0.61 / 0.50 without; official 0.71). The structures are the useful part; complex circuits, which have most of
them, do not lose with the brief.

**Wins the statements do not explain**: 7 of the 19 (ar-2052, ag-2580, amsnet-607, ar-510, ag-1077, ag-1758,
ct-013) show no brief statement the brief draft followed more than the nobrief draft against the official drawing;
with one live draft per pair, part of the +0.034 is sampling noise (the -noprior re-draw spans [-0.031, +0.026]).

#### The redesigned brief (version 2; the default)

`src/n2s/studio/brief2.py` (new; brief.py untouched, so the coupling facts of the r7-kblocks branch reach version 2
through brief_data: coupled windings of the top cell and of cells are rendered when present, transformer structures
like any other). The brief tool gives version 2 (`Workbench.brief_version = 2`); the draft arms' knob `-briefv1`
gives version 1 (`n2s.studio.brief.brief`, byte-identical to b0577d19), `-nobrief` none (`-nobrief-briefv1` is
refused). The record's config carries `brief_version` (2, 1 or None).

What it keeps, drops and rewords (from the diagnosis):

| version 1 | version 2 | why |
|---|---|---|
| header: order of evidence, confidence rule | one header: facts exact, structures may be wrong, the confidence rule, what a percentage means, "Devices and pins: see the netlist." | shorter; the rates need their meaning stated once |
| ports, rails, name pairs, cells, black boxes, parameters | kept as they are | exact facts |
| device list (name kind model: pins / params) | dropped | repeats the netlist of the same request (19-30% of the brief) |
| high fan-out nets | dropped | labelled in 24% dev-wide; not drawing guidance |
| H "net X acts as a supply rail ...; draw it like a rail" | Facts: "rail-like by topology (not by name): X (source of k transistors, no drain on it); such nets are drawn in pieces joined by name like a rail in {{pct:rates.brief_rail_like_labelled}} of dev cases, otherwise as a wire" | electrically right, the drawing cue was wrong (25%) |
| structures with roles, evidence, confidence | kept unchanged, preceded by one "drawn" line per structure type present: the house-rule arrangement and its dev rate at each qualifier present (confidence; cascodes by series / shared node, LLM_SPEC R5 (c); mirrors by one / several outputs) | the useful part (finding 5); the rate tells where a rule is a choice (medium tail centred 39%, several-output reference at an end 26-57%) |
| signal paths (up to 6) | up to 4, plus "(drawn: a signal path's next device stands level with or right of the previous one in {{pct:rates.brief_signal_path_ltr_step}} of dev path steps)" | precise (83%); fewer lines |
| feedback lines | kept (up to 4) with "(drawn: a feedback element stands above or below every forward-path device in {{pct:rates.brief_feedback_outside}} of dev cases; otherwise among them)" | identity useful (losses ag-2455, i2n-1347), H5.2's implication holds in 37% |
| branch lines | dropped | a column in 54% of steps |
| stack levels | dropped | rows by level in 36%; the measured cause (finding 1); H1.4 keeps the order rule |
| H port X probably an input / output | dropped (the Facts keep each port's topology: "drives gates only", "driven ...") | side holds in 41 / 45% |
| H net X is a bias line | dropped (the bias_branch structure names the same line) | auto-named, labelled 0% |
| H circuit function | kept only when its dev precision against the benchmark's type label is >= 70% (FUNCTION_MIN_PRECISION), with "right in N% of dev cases" | RF / LC 50%, mirror / bias 43%, logic 30% are dropped |
| H cell X is probably a ... (by its name) | kept | not measurable, short |

Rates are read from learned_conventions.json (`brief_<kind>_<test>@<qualifier>`, learn_conventions, hold-out
families excluded); a qualified rate is quoted only with 20 or more dev cases (MIN_N), else the pooled rate; a missing
key leaves the rate out (never "n/a"). The house rules are unchanged (R6 is their batch); they still name the brief
("When the brief rates the pair high ...").

Final text (the 5T OTA of the tests, with the current learned_conventions.json):

```
# Circuit brief: ota (5 devices, 8 nets: nmos 3, pmos 2)
Facts are exact. Structures are recognised from the netlist and may be wrong; confidence: high: topology and a name or size cue agree; medium: topology only; low: name only or conflicting cues. A percentage is how often designers drew such a thing that way in the official dev drawings of other circuits: a statistic of drawings, not a fact of this circuit. Devices and pins: see the netlist.

## Facts
ports: vinp[in; drives gates only] vinn[in; drives gates only] vout[out; driven (channel / source output)] vdd[rail_supply; rail] vss[rail_ground; rail] vb[bias; drives gates only]
rails: supply vdd; ground vss
name pairs: vinp/vinn

## Structures
Drawn in the official dev drawings (share of such structures):
- diff_pair: halves level and mirrored 94% (high)
- tail: on the rail side of its pair 97% (high); centred on the pair's axis 85% (high)
- mirror_load: in one row 91% (high)
S1 diff_pair M1,M2 [high]: M1,M2: same type (nmos), common source tail (not a rail), distinct gates vinp/vinn and drains n1/vout; gate nets vinp/vinn are a differential name pair; matched model and size
S2 tail M5 (tail of S1) [high]: M5 drain on tail, the common source of S1 (M1,M2); gate vb is bias-named; source on rail vss
S3 mirror_load ref M3 -> out M4 [high]: M3 diode-connected (gate = drain = n1); M4 on the same gate n1 and source vdd; reference current from nmos M1; reference and outputs carry the drains of S1: active load

## Paths
inputs: vinn, vinp (by names); outputs: vout (by names)
signal: vinn -[M2 g>d]-> vout
signal: vinp -[M1 g>d]-> n1 -[M4 g>d]-> vout
(drawn: a signal path's next device stands level with or right of the previous one in 83% of dev path steps)

## Hypotheses (weak; check against the facts)
H1 single-stage (5T-OTA family) amplifier (basis: input pair S1; mirror load, one output; right in 84% of dev cases)
```

The structure lines for a cascode current mirror (ag-972) read "- cascode: in the column of the device it cascodes
68% (series node), 56% (shared node)"; for ag-1546 "- mirror: in one row 63% (high, several outputs), 92% (medium,
several outputs), 79% (high, one output), 96% (medium, one output); reference at an end of the row 57% (high, several
outputs), 26% (medium, several outputs)".

**Offline report** (DEV_LOG R5 part 3; probe30, the brief section only): brief characters simple 1,693 -> 1,311
(-23%), medium 3,837 -> 2,548 (-34%), complex 5,979 -> 4,700 (-21%); drawing statements per pair 10.0 -> 4.3,
23.8 -> 11.1, 43.7 -> 26.8; statements whose implied drawing holds in fewer than 70% of dev cases 5.4 / 14.8 / 24.8
per pair, all without a per-instance rate, -> 0.6 / 3.1 / 8.9, each with its rate stated; mean dev rate of the
implied drawings 0.63 / 0.58 / 0.58 -> 0.81 / 0.78 / 0.75. Of the statements the brief draft followed against the
official drawing in the 19 + 6 pairs, every stack-level, branch, high fan-out, bias-line and port-direction one is
gone, the rail-like ones are facts with their 25%, the structure ones (medium pairs, tails, a several-output mirror)
are kept with their rates (75%, 39-67%, 26%); the structures that helped in the losses are kept.

**What is not known**: whether Claude follows a rate as intended (a 39% "centred" may still be drawn centred), and
whether a draft without the level rows loses the order the rows gave (H1.4 stays). The live check (draft_only vs
draft_only-briefv1 vs draft_only-nobrief on probe30) decides; the mechanism metric is the share of same-level
devices in one row (0.70 with version 1, 0.56 without a brief, official 0.41).

#### The prior hints, pruned (LLM_SPEC R5 (a); the default)

-noprior changed nothing measurable (-0.003 [-0.031, +0.026], 11 / 5 / 14), so the hints are redesigned, not kept.
Measured offline with the hold-out prior on dev_confirm90 (hold-out families, which the prior was not fit on; DEV_LOG
R5 part 4): the version-1 hints (every orientation, label and port-side decision first, then relations by confidence,
90 lines at most) match the official drawing in 88.0% of 5,451 shown decisions, but by kind: relations 92.2%,
orientation 65.1%, label nets 69.1%, port sides 51.9%. The relation confidence is calibrated (0.70-0.80: 74.3%,
0.80-0.85: 82.5%, 0.85-0.90: 87.3%, 0.90-0.95: 91.6%, 0.95-1.00: 97.4%).

Design: `drivers.confident_hints` (the default): the prior's pairwise relations with confidence >= HINT_MIN_CONF =
0.85 only, most confident first, at most HINT_LINES (90), one line each with confidence and rationale; no orientation,
label or port-side decision; a "not listed" line only when the cap cuts confident relations; no hints section when
none is confident. `drivers.draft_hints` (version 1) stays under the knob -hintsv1 with its header
(prompts.DRAFT_HINTS_V1); -noprior stays (no hints, no prior in selection); -noprior-hintsv1 is refused. The record's
config carries hints_version. Final header (prompts.DRAFT_HINTS, HINT_PRECISION = "95%": 3,658 of 3,831 shown
relations on dev_confirm90, x 95.1%, y 95.5%):

```
# Hints: confident relations of the learned layout prior
Pairwise relations (a's position relative to b; y down) that a layout prior learned from official dev drawings predicts with confidence 0.85 or more; at that confidence they match the official drawing in 95% of held-out dev cases. Follow them unless the circuit says otherwise.
- XM1 below XM3 (confidence 0.99): prior p=0.99; PMOS over the NMOS it connects to (dev 91%)
...
```

Effect offline: 70% of the hint lines kept on dev_confirm90 (simple 48%, medium 60%, complex 85%; probe30 78.5%),
precision 88.0% -> 95.5% (probe30 89.3% -> 96.7%), hint text 5,319 -> 3,489 characters per pair (simple 2,002 -> 931,
medium 6,319 -> 3,637, complex 7,637 -> 5,899); 4 of 90 pairs get no hints section. Whether Claude follows them more
is a live question: R3 measured that Claude's drafts already break only 9.6% of the confident relations (official
6.8%), so the headroom is small.

#### The exemplars, sharpened (LLM_SPEC R5 (b); the default)

-noex lost -0.032 [-0.076, +0.006] (tau_y, col_ari, pair_recall), so the exemplars are kept and sharpened, not
grown. Design:
- run_draft asks the exemplars tool for k = 3 with `min_sim` = EX_MIN_SIM = 0.6 (the R1 gate: copies below 0.6
  lose). The tool's schema has the new optional argument (tools.py: `min_sim`, number 0..1); without close exemplars
  it answers "No close exemplar: no official dev drawing has a topology similarity of 0.60 or more to this circuit."
  and the draft request has no exemplar section (the record notes it).
- `drivers.exemplar_section`: the top exemplar, when the R1 device match covers at least half of the circuit
  (C_MIN_COVERAGE), transferred onto the query's device names (`n2s.transfer.transferred_grid`: each matched device
  at its counterpart's row and column of the official drawing, the dev index's 0.35-pitch slot grid, with the
  counterpart's orientation in words; every device, no cut at 30; the unmatched devices; the port sides and label
  nets of that drawing on the query's nets, auto-named internal nets left out as R4 does); the other exemplars (and
  the top one when its match is too thin) as the tool lists them, under their own header.
- `-exv1`: the version-1 section (k = 3 at any similarity, "# Exemplars", grids in the exemplar's names cut at 30);
  `-noex` stays; `-noex-exv1` is refused. The record's config carries exemplars_version, ex_min_sim and
  exemplar_transfer (exemplar, sim, coverage, matched, shown).

Final text (ar-4369, dev, simple; prompts.DRAFT_TRANSFER and DRAFT_OTHER_EXEMPLARS):

```
# Arrangement of a similar official drawing, transferred onto your devices
ag-71 (amplifier, similarity 0.67); 83% of your devices matched. Rows and columns of YOUR devices in that drawing:
r0: c0 RD1 res V | c2 RD2 res V
r1: c0 XM1 nmos gate L | c2 XM2 nmos gate R
r2: c1 IQ isrc V
Unmatched: RL
Port sides there (your nets): v1 L, v2 R, vO1 L, vO2 R
Use it as the starting arrangement where the circuits correspond; change it where your circuit differs.

# Other similar official drawings (their device names, not yours)
[2] amsnet-189 sim=0.67 type=current_mirror src=amsnet "Resistively loaded NMOS differential pair with tail current source ISS"
  r0: c0 RD1 res V:p | c2 RD2 res V:p
  ...
```

Offline (DEV_LOG R5 part 5): a close exemplar exists for 21 of 30 probe pairs (41 of 90 on dev_confirm90), the
transfer is shown for all of them (mean coverage 0.94, at least 0.70); the 7 probe (9 dev90) close pairs whose top
grid was cut at 30 devices now list all their matched devices (32-43). Exemplar section characters simple 1,126 -> 622,
medium 1,813 -> 579, complex 3,075 -> 2,796 (probe30 means, pairs without a close exemplar count 0).

#### The whole request, and the live check

Whole draft request (probe30 means, characters; rebuilt offline with the code's own functions, the version-1 rebuild
equal to the saved b0577d19 request on 30 / 30 pairs): simple 18,047 -> 16,264 (-10%), medium 29,067 -> 24,007
(-17%), complex 38,191 -> 35,270 (-8%); dev_confirm90 18,531 -> 16,394, 26,914 -> 21,887, 34,645 -> 30,029. The house
rules (7,996) are unchanged.

Arms for the live check (run_studio resolves them; nothing was run live here):
- `draft_only` (all R5 defaults: brief v2, confident hints, sharpened exemplars),
- `draft_only-briefv1` (the version-1 brief, everything else the defaults), `draft_only-nobrief` (no brief);
- likewise `-hintsv1` / `-noprior` and `-exv1` / `-noex` for the other two sections;
- `draft_only-briefv1-hintsv1-exv1` sends the b0577d19 request (the offline rebuild is byte-equal on 30 / 30).
The existing runs/r7/dev/draft_only*.jsonl hold b0577d19 records: the new runs need their own out-root, since
analyze7 refuses an arm whose records come from several code versions.
