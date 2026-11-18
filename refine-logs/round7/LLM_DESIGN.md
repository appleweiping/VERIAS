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
