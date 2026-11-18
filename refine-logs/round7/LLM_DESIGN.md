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

## 7. Prompt change: mutual inductance (K cards), 2026-11-18 (branch r7-kblocks; ENGINE_ISSUES 12)

The gate now keeps K cards, and the framework completes every coupling a drawing lacks before staging
(`xschem.completed_couplings`, recorded in the version's `checks['couplings_added']` and note), so a draft never
has to write one. What the drafting model is told, identically in the LLM-direct baseline and the draft arms
(`llm_direct7.symbol_table(circuit)` and `instance_attributes(circuit)`, called the same way by
`llm_direct7.run` and `drivers.run_draft`; prompt parity holds by construction):

- the symbol table gains `llm_direct7.COUPLING_NOTE` (the annotation symbol `n2s_k.sym`, its attributes and the
  netlist line it produces; that the framework adds every K card of the drawn cell the file lacks, below the
  drawing, so the model need not write them; that one it writes must match its card; that K cards inside another
  `.subckt` are not part of this drawing);
- the instance attribute list gains one optional line per K card of the drawn cell, with the exact attribute
  block (`{name=K12 inductors="L1 L2" value=\{k\}}`).

Both additions appear only for decks with K cards (dev 26, val 8, test 19 of the benchmark); every other prompt is
byte-identical to before, so replay caches and earlier results stay valid for them. The brief (draft arms with
context, and the studio's `brief` tool) lists the coupled windings as facts and as `transformer` structures
("transformer: Lp1a, Lp1b, Lp2 share winding Ls (KTF3, KTF4, KTF5; k=1)"), so a model can place coupled windings
next to each other. No model call was made for this change: the effect on Claude's existing dev drafts was measured
by re-staging their saved files (ENGINE_ISSUES 12: same verdicts and DF-X, couplings now completed and checked).

## 8. Prompt change: role-sided named block symbols, 2026-11-18 (branch r7-kblocks; ENGINE_ISSUES 13)

Drafts could draw a sub-circuit instance only with the generic `n2s_sub<n>.sym` (pins p0..p<n-1> in port order,
first half left, rest right), so op-amp inputs could land on the right and supplies on the sides. Each definition the
drawn cell instances now has a role-sided named-pin block `<definition>.sym` (the engine's block geometry, pins named
exactly as the ports; `io/xschem_hier.role_blocks`), shipped into the job directory by the Session. What the drafting
model is told, identically in the LLM-direct baseline and the draft arms (`llm_direct7.symbol_table(circuit)` and
`instance_attributes(circuit)`, the same calls in `llm_direct7.run` and `drivers.run_draft`; parity by construction):

- the symbol table gains, after the marker line and before the coupling note, `llm_direct7.BLOCK_NOTE` verbatim:

```
  Sub-circuit blocks of this netlist: one symbol per .subckt definition the cell instances, <definition>.sym,
    shipped with the job. Its pins are named exactly as the definition's ports and listed in port order (the
    instance card's terminal order); their sides follow their roles: inputs, bias and control pins on the left,
    outputs on the right, supplies on top, grounds at the bottom. Use it for the instances of that definition
    (attributes below); n2s_sub<n>.sym is still accepted.
```

  then one line per definition (`llm_direct7.block_lines`): `  <file> (.subckt <model>): kind=subckt pins
  <port>(x,y) ... ; left <ports>; right <ports>; top <ports>; bottom <ports>` (pins in port order as offsets from
  the instance origin; only the sides that have pins), e.g. for ag-3030:

```
  opamp.sym (.subckt opamp): kind=subckt pins VDD(30,0) VSS(30,80) INP(0,30) INN(0,50) OUT(100,30); left INP INN; right OUT; top VDD; bottom VSS
```

- the instance attribute line of such an instance names the symbol, each pin (port spelling) with its net and side,
  and the attribute block: `  <name> [<port>-><net> <side>, ...]: C {<file>} x y rot flip {name=<name>
  disp=<name> model=<model>[ <param>=<value> ... format="@name @pinlist @symname <param>=@<param> ..."]}`, e.g.

```
  X1 [VDD->VDD top, VSS->VSS bottom, INP->VSS left, INN->n2 left, OUT->vco right]: C {opamp.sym} x y rot flip {name=X1 disp=X1 model=opamp}
  X2 [VDD->VCC top, VIP->vin left, VIN->n1 left, VOUT->vout right]: C {icm_ideal_comparator_vdd.sym} x y rot flip {name=X2 disp=X2 model=icm_ideal_comparator_vdd vlow=0 vtransition=1m format="@name @pinlist @symname vlow=@vlow vtransition=@vtransition"}
```

  (it replaces the old line `C {n2s_sub<n>.sym} ... {name=X1 disp=X1 model=opamp format="@name  @model"}`, whose
  format had lost the pin list; the gate never used a draft's format beyond its parameters).
- unchanged: the generic line `n2s_sub<n>.sym (n = number of pins, up to 24): a sub-circuit block; pins p0..p<n-1>
  ...` stays in every symbol table, and the gate accepts both symbols.

Only decks whose drawn cell instances a sub-circuit defined in the deck get the change (dev 559, val 268, test 488;
dev_confirm90 21, dev_probe30 5); every other prompt is byte-identical (checked by hashing the two sections for all
6295 decks), so replay caches and earlier results stay valid for them. The studio prompts
(`studio/prompts.py`: DRAFT_REQUEST and the engineer's prompts) carry no symbol text of their own; a comment there
records the change. No model call was made: Claude's existing dev drafts of the 21 pairs (29 staged of 31, in order,
stopping at the first deliverable) re-stage with the same verdicts, shas and DF-X, and hand-converted drafts with the new symbols stage deliverable on 19 of 21 pairs
(ENGINE_ISSUES 13). Whether Claude's layouts improve with the named symbols needs the next live dev run.

## 9. One symbol per definition (2026-11-18, review of section 8)

`llm_direct7.BLOCK_NOTE` gains one sentence (same text in LLM-direct and the draft arms):

```
    (attributes below); n2s_sub<n>.sym is still accepted. Draw every instance of one definition with the same
    symbol (all <definition>.sym or all n2s_sub<n>.sym; any rotation or flip): they share one cell symbol.
```

Reason (ENGINE_ISSUES 15): a drawn cell gets one cell symbol, so instances of one definition drawn with both symbols
cannot be delivered (stage error, now naming both instances); rotated / flipped role blocks are now staged correctly.
Only the decks whose prompts changed in section 8 change again (the same set: dev 559, val 268, test 488;
dev_confirm90 21); every other prompt is byte-identical. Results recorded before section 8 stay valid only for the
unchanged decks (see section 10 for the LLM-direct re-run requirement).

## 10. Prompt provenance and what must be re-run (2026-11-18, review of sections 7-9)

- Every model record now carries `mechanics_sha` (`llm_direct7.mechanics_sha`: sha256 of the symbol table and the
  instance attributes the model is shown for the deck, 16 hex), from run_direct.py and run_studio.py (model arms and
  their derived records). analyze7 refuses a paired table when two model arms on a pair carry different values, or
  one carries none ("unrecorded", every record before this change).
- Consequence: the existing LLM-direct dev records (90, code 70299bc6, no sha) cannot be tabulated against draft
  arms run at this commit. Their prompts differ on 22 of the 90 dev_confirm90 pairs (b62c609e -> HEAD: the 21 block
  pairs and ag-1157); LLM-direct must be re-run at the draft arms' commit, on all 90 pairs (the refusal covers all
  90 because the old records have no sha). Earlier statements that results stay valid for unchanged decks hold for
  the prompt text, but a paired table needs the recorded sha on both sides.
- Brief (brief arms only; ENGINE_ISSUES 16c): cell windings now resolve `{k}` per instance; the 16 ct_inductor decks
  (dev 10, val 2, test 4) read "L1 and L2 not magnetically coupled: K12 k={k} = 0 in the definition and in every
  instance (...)" instead of "L1 and L2 coupled (K12; k={k})"; and the brief no longer depends on PYTHONHASHSEED
  (ag-1157's cmfb structures had a seed-dependent order). The direct baseline and the draft arms' drafting text
  (symbol table, attributes) are unaffected by the brief; the parity test now compares the two first requests byte
  for byte on ar-4369, ag-1103 and ag-1122.

## 11. LLM-side changes from the layout-judgement diagnosis (LLM_SPEC.md R0-R9; branch r7-llm, numbered 7 there)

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
- Orientation: `orient_view(dev, version)` drops `CONTROL_PINS` (`{"switch": ("cp", "cn"), "vccs": ("cp", "cn"),
  "vcvs": ("cp", "cn")}`) before `drawing.orientation_descriptor` and before the pin-role map. A switch, a vccs and
  a vcvs are then compared as two-terminal parts: the axis of the output branch p-n, and which end is up or left,
  with the ends matched through the net map. A flip of the control pins alone no longer counts; a flip of the
  output pins does. Version 1, and every other device, is unchanged (cccs / ccvs are 2-pin kinds). `drawing.py`
  is not touched.
- Controlled sources (amended 2026-11-18, before any val or test read): R0 first named the switch only. The vccs /
  vcvs are the same artefact (176 of 177 dev official ones are drawn with 2 pins, against our 4-pin symbol), so
  they joined it. Every version-2 score names the kinds (`dfx_control_kinds`, from `fidelity.version_fields`), and
  `analyze7.py --dfx 2` refuses a version-2 record without the field or with other kinds
  (`DFX_CONTROL_KINDS`): re-score it with `rescore_dfx.py`, which also attributes a shift to `controlled_source`.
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
> the control pins (cp, cn) of a switch and of a voltage-controlled source (vccs, vcvs), and label_f1 is undefined
> when the reference has no label nets. Nothing else differs. Version 1 stays a column.

**Not done, as the spec says:** rails stay in label_f1 (dropping them: -0.007).

**Effect:** offline numbers are in DEV_LOG.md (R0 entry). LLM-direct dev_confirm90 moves 0.622 -> 0.634. Every arm
goes up (+0.007 to +0.025) and no pair goes down. Paired differences between arms move by at most 0.009. The twin
ceiling moves 0.785 -> 0.801. The controlled sources add +0.0005 on LLM-direct dev_confirm90 (0.6342 -> 0.6347:
ar-10, ar-3941) and +0.0009 on every probe30 arm (ar-3941, the same +1/36 in each), so no paired difference
between those arms moves; the twin ceiling stays 0.801 (DEV_LOG.md, "DF-X version 2 amended").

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
  - Corrected (r7-llm review): this step only reconsiders exact structural ties, and the name terms (0.4 + up to
    0.2) sit inside the Hungarian score, so a name match could override a real structural difference (ar-4585 ->
    ar-3583: each collector resistor on the other branch). `match` therefore also makes the name-free assignment
    (structure only, names breaking ties in the coherence step) and keeps whichever has the higher coherence over
    the whole map, the named one on a tie (`coherence`; recorded as `match_variant`). Names can no longer split a
    structure the name-free map keeps whole. The choice is reference-free (no DF-X entered it).
  - The result: each symmetric half stays on one side, and each of the query's pairs lands on one exemplar pair,
    so it is drawn mirrored where the exemplar is (test: a fully differential stage whose exemplar numbers its
    loads against its inputs).
- `net_map`: a majority vote of the matched pins. MOS d/s and passive ends are read straight or crossed, whichever
  agrees better with the rail and port classes.
- `transfer_plan`:
  - Reads `plan_from_drawing(exemplar official, exemplar circuit, pin=True)` and re-keys rows, cols, orient, axis,
    flip_h, xy and not_carried through the device map. flip_v is dropped when the transistor kinds differ.
  - `first` is re-bound through the net map. label_nets and port_side go through the net map; rails are left out
    and port sides are kept only for the query's ports. The query's auto-named internal nets (brief net class
    'internal') are left out of label_nets as well (r7-llm review: R4 applied on the query's side too, as the
    transferred grid of the request already did; 17 nets on 10 of the 41 gated dev90 pairs).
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
    best-scored version of C's lineage (`select_policy`, `lineage`). A version the policy replaced (B_unmirrored)
    is never in the final pool (r7-llm review).
  - Knobs:
    - `-nocopy`: no C. The arm is exactly as before R1: same versions and shas, tested.
    - `-copyprefer`: the loop arms use the prefer_c policy (replaces `-copylearned`: learned is the default since the
      r7-llm review).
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

The arms' default is `C_POLICY = "learned"` (r7-llm review; it was "prefer_c", the spec's rule). The +0.034 of
prefer_c was measured on no-context drafts; with context (the pilot drafts; since R5 (b) the transferred exemplar is
in the draft request itself) prefer_c - llm_draft is -0.006 [-0.047, +0.040] 9/9/12 under the current score, learned
- llm_draft +0.000, and C is the least readable candidate. Pre-registered before the live dev_confirm90 run
(EXPERIMENT_PROTOCOL) and confirmed on val. Under it C is close to inert (the learned score picks it on 6 of 30 pilot
pairs, for no net change).

**Hold-out:**
- Exemplars are dev official drawings of other families, as for the draft's exemplar context.
- The threshold 0.6 was chosen by the lens on these same 90 pairs. It is not re-tuned here; the sensitivity is
  reported, and the threshold is confirmed on val before test.

**What the offline numbers say** (DEV_LOG R1):
1. **On Claude's no-context drafts, the spec's +0.03 holds, but it is fragile and in-sample** (rank tests added by
   the r7-llm review). These are LLM-direct's, replayed byte-identically through the draft arm.
   - The gated rule (C, else claude_pin) gives +0.034 [+0.009, +0.063] over claude_pin over 90 pairs. Version 1
     reproduces the lens exactly: 0.640 -> 0.674.
   - Version 2 also holds (0.654 -> 0.688).
   - Wilcoxon p 0.064, sign p 0.64 (22 W / 18 L): not significant. Nine pairs carry all of it (ar-2010 alone 23%);
     without the top 3 pairs +0.017 [-0.001, +0.038], without the top 5 +0.009.
   - The threshold 0.6 is in-sample: chosen by 2-fold cross-validation the rule gives +0.028 (5-95%: +0.018 to
     +0.035). EX_MIN_SIM = 0.6 inherits it.
   - Against claude_pin as drawn now (B' + R4) the rule gives +0.028 before the review's matcher and label fixes and
     +0.033 [+0.008, +0.060] 22/50/18 after them (Wilcoxon p 0.055).
2. **The gain is AnalogGenie sibling retrieval.** Exemplars whose ids are within 5 of the query's (the same source
   batch, another exact-topology family: ag-1546 / 1547, ag-2526 / 2527, ar-2010 / 2009) give +0.120 (n=16), 6-100
   apart +0.086 (n=14), more than 100 apart or from another source -0.002 (3 W / 7 L, n=11); without the analoggenie
   -> analoggenie pairs the rule gives -0.0004. The family split does not separate such siblings; val reports the C
   gain split by sibling status (EXPERIMENT_PROTOCOL).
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
   change side change the routes. Paired (r7-llm review): B' alone +0.20 crossings (p 0.080) and +0.8 bends (n.s.);
   B' + R4 +0.75 crossings [+0.30, +1.30] (p 0.0015) and +4.1 bends (p 0.0005), mostly R4's. Bends exceed the
   official level for every B variant (17.6-21.8 against 11.2).
3a. **The facing, measured apart** (r7-llm review; n2s.fidelity pair_facing, a secondary column): over the official's
   neighbour mirror pairs, B -> B' + R4 moves pair_mirror_nbr +0.125 and pair_facing +0.103 [+0.054, +0.156]
   (p 0.0003): most of B''s mirroring comes with the official's facing (72 of the 102 flagged pairs the official
   mirrors), the gate-only pairs do not (9 of 18). DF-X itself cannot tell (a mirror decision weighs twice in DF-X,
   5 times a lone flip, and pair_recall is facing-free).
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
2. **Mirror findings carry the measurable value, but the selection gain is in-sample.** Applying every one to
   Claude's drafts would give +0.0082 [+0.0046, +0.0126] on dev90 (complex +0.019; pilot drafts +0.0086), almost all
   pair_recall; with the opposite facing it would give +0.0073: DF-X does not tell the facings apart (pair_facing does:
   0.543 with the rule's facing, 0.461 with the opposite, p 0.057). Through the selection term (w = 4) llm_draft
   gains +0.0098 [+0.0021, +0.0195] on the pilot, in-sample (the weight was calibrated there; 5 W / 0 L, exact sign
   and Wilcoxon p 0.0625; the replay through run_draft gives the same 0.6819), and +0.0057 [+0.0021, +0.0101] over
   LLM-direct's dev90 sets. That check is not independent: it contains the 30 calibration pairs, which give +0.0130
   (+0.0076 of it the label-only term on ag-2460 and i2n-1347). **On the 60 other pairs A / B is +0.0020 [-0.0008,
   +0.0055] 8/49/3, Wilcoxon p 0.32, not significant; A / B / C +0.0069 [+0.0012, +0.0140] 10/47/3, p 0.068.** The
   gain comes from picking B' where A has mirror findings, which the term rewards by construction (B' zeroes the mirror
   share), so it is no independent evidence for the rule. The official drawings break the rule too: 25 of 90 flagged;
   14.6% of their ruled pairs are flagged as fixable findings against Claude's 40.5%, and with the conflicts the rule
   breaks 27.6% of the official ruled pairs against 54.5% of Claude's.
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
- The selection weight: w = 4 (chosen; dev-tuned, confirmed on val with this w pre-registered) moves llm_draft's
  picks from A to B' on 5 of 30 pilot pairs and on 23 of 90 dev90 pairs (21 A -> B', 2 B' -> A; 19 net), for an
  in-sample +0.010 (pilot) and an out-of-calibration +0.0020 (n.s., the 60 non-probe pairs), at a significant
  readability cost (dev90 picks: crossings +0.58, bends +4.5, both p <= 0.0005). w = 0 keeps the arrangement summary
  recorded but out of the score; a larger w gains more on A / B (pilot +0.014 at 8; the pilot's leave-one-out choice
  is 32) and loses on A / B / C.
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
- `draft_only-briefv1-hintsv1-exv1` sends the b0577d19 request except for the house rules (corrected, r7-llm
  review): the offline rebuild was byte-equal on 30 / 30 at R5, but R6 rewrote the house rules (and the r7-llm review's
  hold-out moved their rates), and no knob restores the old text; a replay at HEAD misses the cache (ag-1077, ag-1446,
  ag-1211; 46 lines differ, all in the house rules). No -rulesv1 knob was added: every arm is re-run at one commit.
The existing runs/r7/dev/draft_only*.jsonl hold b0577d19 records: the new runs need their own out-root, since
analyze7 refuses an arm whose records come from several code versions.

### R6 / R8 / R9: the house-rule, brief and convention batch (one change to every model prompt)

Numbers: DEV_LOG "R6 / R8 / R9". Code: scripts/r7/learn_conventions.py (house_batch, mirror_kind, bands, position),
n2s.studio.brief2 (symmetric_pairs, bridging_passives, converter_trains, r8_items; `brief(..., r8=False)` is the R5
text), knowledge/house_rules.md, drivers.rules_fields, scripts/r7/analyze_r6.py -> results/r7/r6_rules.json.

**First question: are the house rules badly designed?** No. The live knob arm draft_only-norules (house rules taken
out of the draft request, everything else equal) is -0.037 [-0.066, -0.008] DF-X v2 against draft_only (8 W / 4 T /
18 L; v1 -0.033), medium -0.066, complex -0.047, simple +0.003. Measured on the drafts with the same code that fits
the rates on the official drawings, the rules move what they address: symmetric neighbours mirrored 42% with the
rules and 17% without (official 83%), medium-confidence pairs level and mirrored 59% / 23% (official 64%), input
pairs outward 70% / 42% (73%), gates facing their net 65% / 57% (66%), internal nets labelled 21% / 54% (0.5%),
gate-only ports on their nearest edge 45% / 28% (62%). So the structure stays, and the batch is held to two rules of
its own: every convention rule states its measured rate (test_rules_r6), and the text grows only where a measured
gap asks for it. Where the drafts follow a rule more than the designers do, the rule is reworded, not reinforced:
supply markers (215 drawn in the 30 drafts with the rules, 49 without, 40 official: the old H6.5 asked for local
supply symbols at each pin), cascodes on a series node in their column (100% vs 79% official), mirror references at
an end (97% vs 79%), named nets between neighbouring devices labelled (45% vs 6%).

**What changed in house_rules.md** (rendered 7,981 -> 8,536 characters, 36 -> 32 rules; per rule: DEV_LOG)

| rule | change | rate (dev, hold-out families excluded) | why |
|---|---|---|---|
| H1.1 | rate added | no foreign device inside a recognised structure's box 82% (5,010 / 6,091) | rule had no rate |
| H1.2 | absorbs H5.1 | inputs left of outputs 97% (601); signal-path step level or rightward 83% | H5.1 repeated H1.2 without a rate |
| H1.3 | dropped (into H4.2) | "usually left or below": bias diode left 53%, right 25% | spec R6 H1.3 / H4.2; prescriptive and broken in half the cases |
| H2.1 | exception added | clocked pass switch horizontal 86% (199 / 232; AnalogGenie 90%, analogretriever 17 / 18, amsnet 6 / 6, image2net 4 / 16); other MOS between two non-rail nets 8% | spec H2.1 exception; Claude drew 0 of 827 MOS sideways |
| H2.3 | split by end | one end on a rail: vertical 96% (4,327), that end toward its rail 97%; between two signal nets no strong axis: capacitors horizontal 67%, resistors 44% | replaces "bridging parts lie horizontally" (spec do-not; the readability branch's two-terminal text, measured part) |
| H3.6 | split by node | series node same column 68% (771), shared node 56% (919) | spec H3.6 (dev90 73% / 41%; dev-wide the split is smaller) |
| H3.7 | new | mirrored 80% (shared gate, 2,941) / 75% (shared channel, 1,306); inward 68%, cross-coupled 91%; outward 72%; rail-only outward 42% (no rule) | R2; drafts mirror 42% vs official 83% |
| H4.1 | distribution rate | one row: one output 91% (723), bias distribution 71% (159) | spec's "not drawn as one row" is contradicted (71% one row): written as a rate only |
| H4.2 | both sides | outside its users 78%; left 53%, right 25% | spec H1.3 / H4.2 |
| H4.3 | dropped | - | unmeasured, overlaps H4.2 |
| H5.2 | reworded | stage-bridging element within 1.5 pitches of its transistor 96% (169); multi-stage feedback outside the forward path only 37% | "outside the forward path, never across the input row" was broken in 63% |
| H6.2 | span rule | named nets 4 or more rows + columns apart: bias labelled 83%, other named 56%; nearer 28% / 7% | the readability branch's label policy (span 4), measured; drafts label near named nets 45% vs 6% |
| H6.3 | rate added | clock nets labelled 76% | - |
| H6.4 | rate added, clause dropped | more than half label-only: 1 of 2,391 dev drawings | "no two labels on neighbouring pins" is H6.2's near rate |
| H6.5 | rewritten | ground in marker-joined pieces 84%; supply in pieces 17% (<= 10 devices), 38% (11-25), 51% (> 25); supply-like VIN labelled 25%; declared rail ports keep their port pin | spec H6.5 (size dependence measured, no "never an iopin") |
| H7.1 | gate-only ports | nearest edge 56% (3,033), inside 20% | spec's "nearest edge, never inside" is contradicted: written as "no strong side" with both rates |
| H7.2 | reworded | opposite sides 43% / one side 31%; outputs 37% / 48% | "most often opposite" was broken in 57% |
| H7.3 | absorbs H7.4's name clause | supply symbols top 67%, ground bottom 62% | - |
| H7.4, H8.3 | dropped | - | unmeasured (port leads: engine / checker; empty quadrant: H8.1's utilisation) |
| H8.4, H9.2 | shortened | - | checker defect definition and review order (no convention) |

Rules without a rate after the batch: H8.4 (a defect definition the checker reports) and H9.1-H9.4 (the review
procedure). Not written (the spec's do-not list and contradicted texts): no "never an iopin", no bridging-caps
horizontal default, no stack-level or flow-direction rule, no global gate-side rule, no "bias left" default.

**The readability branch's proposed texts** (n2s_read refine-logs/round7/READABILITY.md, "Proposed house-rule text",
steps 1-3), each checked against the dev rates:
- step 2, two-terminal axis: "parts in a current branch stand vertical, with the end nearer the supply on top" is
  measured (96% / 97%) and is in H2.3; "series parts in a signal path lie horizontal" is not supported (53%; resistors
  44%) and is in H2.3 as rates only; the plan syntax (`axis`, `first`) is that branch's and is not in these rules,
  which LLM-direct shares.
- step 3, label policy: the span criterion is measured (named nets far 52%, near 7%) and is H6.2; "an internal node
  shared by distant stages" is left out (internal nets 0.4% labelled); "the engine does this by itself when the plan
  has no label_nets" describes that branch's engine and is left out until it merges. "A supply not named as a rail is
  not labelled like a signal" is measured (25% labelled) and is in H6.5; "draw it as a rail along the top" is not
  measured and is left out.
- step 1: `islands` is that branch's plan key (left out); "a pass switch is drawn upright here" contradicts the
  measured convention (86% horizontal) and is left out; the engine dropping rotated transistors in B / C is an
  engine limit (spec R6), not a convention.

**R9: type conventions.** A type rule is written only where one side passes about 70% in the sources that have the
type. None qualifies beyond the clocked pass switch, which is in H2.1:
- comparator latch: stacked above or below the input pair 61% (31; comparators 10 / 16), above 42%, right 29%;
- bandgap core: left third 60% overall, but AnalogGenie 79% (156) against analogretriever 9% (45, middle 84%) and
  image2net 28% (25): AnalogGenie style, not a rule (as the spec warned);
- LDO: one band 83% (53), so no two-band rule; pass device right of the error amplifier 81% (47), but 43 of the 47
  are AnalogGenie and H1.2 (outputs right) already implies it;
- capacitor arrays (three or more capacitors on one net): neither row nor column in 78% (54).

**R8: brief additions** (each only where at least about 70% of the dev official drawings follow what it implies;
brief2 checks the learned rate at run time against R8_MIN_PRECISION 0.70, so a refit that drops a rate below it
drops the item):

| candidate | drawing implication tested | dev rate | added |
|---|---|---|---|
| common-gate pairs (same kind, one shared non-rail gate, no other such partner, not a brief structure, not clocked) | level and mirrored | 79% (348 / 442; the four main sources 77-91%) | yes: one "common-gate pairs" line, up to 12 pairs |
| gate+channel symmetric pairs | level and mirrored | 66% (325) | no |
| shared source / drain symmetric pairs | level and mirrored | 40% (310) | no |
| mirrors: "drawn mirrored" as the drawing hint | reference and each output opposite gate sides | one output 86-90%, high several 74%, medium several 61% | yes, per qualifier, left out where below 70% |
| mirror loads | reference and output mirrored | 84% (500) | yes |
| stage-bridging passive at depth gap 1 (gate-to-drain of one transistor) | within 1.5 pitches of that transistor | 96% (169); control: other connected passives 65% | yes, no orientation cue (horizontal 68%, outside the path 63%) |
| switching-converter hypothesis (half bridge on an inductor) | recognition: benchmark type power | 88% (97 circuits) | yes, with |
| | power train left to right | 52% per step (204), 46% whole | not stated |
| | inductor lying horizontal | 91% (102) | stated |
| per-structure "mirrored" for diff / cross-coupled pairs | - | already the brief's "level and mirrored" rate (R5) | unchanged |

The first converter detector (an inductor with a MOS channel on one end) fired on oscillators and RF circuits (power
4 of 63); the half-bridge detector fires on 97 dev circuits (hold-out families excluded), 85 of them power, and on 6
dev_confirm90 pairs: the 5 power pairs ag-1211, ag-1223, ag-1324, ag-1444, ag-1446 and the RF pair ag-591. Coupled windings (K cards) are the other branch's; not
duplicated here.

**Final texts** (rendered; the brief's new lines as they read for a probe pair):

```
- H2.1 ... Exception: a clocked pass switch (gate on a clock or phase, channel between two non-rail nets) lies
  horizontally in the line it interrupts, gate up or down (86% of 232; such a MOS without a clock 8%).
- H2.3 A two-terminal part with one end on a rail stands vertical (96%) with that end toward its rail (97%); current
  and voltage sources stand vertical (98%, 95%). Between two signal nets there is no strong axis: capacitors lie
  horizontal in 67%, resistors in 44%.
- H3.6 A cascode device on a series node (the node joins only it and the device it cascodes) stands directly above
  (NMOS) or below (PMOS) that device in its column (68%). Where the node also feeds other devices (a folding or output
  node) it shares the column less often (56%): place it with the branch its current follows.
- H3.7 Mirror symmetric neighbours: two transistors of the same kind side by side in one row that share a gate net or
  a non-rail source or drain net are drawn as mirror images, not with both gates on one side (80% and 75% of dev
  cases). A shared gate net (a mirror, a bias line): gates face each other (68%; cross-coupled pairs 91%). A shared
  source or drain net (a differential pair, one output node): gates face outward (72%). Sharing only a rail: no
  preferred facing (outward 42%); follow the gate nets (H2.2).
- H4.1 The devices of a bias mirror share one row (91% with one output; a bias distribution whose outputs feed
  different blocks 71%). The diode-connected reference stands at an end of the row (85%), on the left in 75% of those
  cases.
- H5.2 A compensation or feedback element around one stage (a Miller capacitor, a resistor from a transistor's drain
  back to its gate) stands next to that transistor (96% within 1.5 pitches). Feedback across several stages lies
  above or below the whole forward path in only 37%: keep its wires short.
- H6.2 An anonymous internal node is a wire, even when long. A named net (a bias line, a clock, a reference) becomes
  labels mainly when its devices stand far apart: at 4 or more rows plus columns apart, bias nets are labelled in 83%
  and other named nets in 56%; nearer, in only 28% and 7%: draw the short wire.
- H6.5 Ground: a local ground symbol at each ground pin (ground nets in several pieces joined by markers in 84% of dev
  cases). Supply: one wired rail along the top with one supply symbol; supply nets come in pieces in only 17% of
  drawings up to 10 devices, 38% at 11-25 and 51% above, where supply pins lie far apart. A supply-like net without a
  rail name (a regulator's VIN) is labelled in only 25%: wire it. Do not request labels for rails. A rail that is a
  declared port keeps its port pin (the check needs every declared port), beside its rail symbol.
- H7.1 ... A port that drives only gates (a bias or control input) has no strong side: most often the edge nearest
  the gates it drives (56%), inside the drawing in 20%.

common-gate pairs (same kind, one shared gate net, no other such partner; drawn level and mirrored in 79% of dev
cases): XM16/XM17 (VB3)
- mirror: in one row 92% (medium, several outputs), 96% (medium, one output); reference at an end of the row 26%
  (medium, several outputs); reference and each output as mirror images 90% (medium, one output)
stage bridge: cap Cm2 joins the gate and the drain of XMD1 (VO1 / n8): compensation or feedback around one stage
(drawn: within 1.5 device pitches of the transistor it bridges in 96% of dev cases)
H2 switching converter: the power train switch node VX3 (XM4, XM3) -> L1 -> XM17, XM1, CFLY is the main path (basis:
a half bridge on inductor L1; right in 88% of dev cases; drawn with the inductor lying horizontal in 91%)
```

**Records and parity.** The draft arms record `rules_sha` (sha256 of the rules text, 16 hex digits, None under
-norules) and `rules_chars` in their config, as scripts/r7/run_direct.py records them for LLM-direct; both come from
the same `n2s.studio.brief.house_rules()`, and the parity test (draft_only-noprior-nobrief-noex sends LLM-direct's
request byte for byte) still holds. The rules sha changes with this batch, d8366a9d0b6ac366 (7,981 characters) ->
f09c1aff7ad66030 (8,536): LLM-direct's dev90 records carry d8366a9d0b6ac366; the knob runs used the same text but
did not record it (the draft configs had no rules_sha before this change), so a comparison across the batch needs
fresh runs of both.

**Decisions for the lead.**
- Live check of the batch: llm_direct and draft_only at this commit vs their b0577d19 records is confounded by the
  R5 changes for draft_only; the clean rule comparison is llm_direct (new rules) vs llm_direct (old rules) on probe30,
  mechanisms: symmetric neighbours mirrored (42% -> official 83%), supply markers per drawing (7.2 -> official 1.3),
  near named nets labelled (45% -> 6%), clocked pass switches horizontal (2 probe instances; dev90 22).
- The clocked-pass exception rests mostly on AnalogGenie (192 of 232); image2net keeps them upright (4 / 16).
- Engine follow-ups (the readability branch): the rail policy of B / C (supply one wired rail in small drawings) and
  rotated pass switches in pinned plans; until then H2.1's exception and H6.5 reach A (the draft) only.

### r7-llm review fixes (design changes; DEV_LOG "r7-llm review fixes" has the numbers)

**Hold-out with near duplicates** (`n2s.topo_sim.holdout_ids`):
- Anything fitted on dev official drawings for dev evaluations leaves out the dev_confirm90 families and every dev
  pair at topology similarity >= NEAR_DUPLICATE_SIM (0.99) to a dev_confirm90 pair: 21 isomorphic pairs in other
  families, 139 pairs in all.
- Both `train_prior.py --holdout` (the retrained hold-out prior) and `learn_conventions.py` (the regenerated
  knowledge file) use it, so a dev query never trains its own drawing in through an isomorphic twin.
- The rendered house rules change by a few counts and percentage points (rules sha caf21ea26fd8da5f). The quoted hint
  precision stays 95% (re-measured 95.5%).

**Matcher** (`n2s.transfer.match`):
- It makes the named and the name-free assignment and keeps the one of higher reference-free `coherence` (the query's
  adjacencies kept + 2 x its own pairs kept; the named one on a tie).
- `transfer_plan` records `match_variant` and both coherences. It drops query label nets of brief class 'internal'.

**C policy:** the arms' own policy is `learned`; `-copyprefer` gives prefer_c. Both are still recorded and derived
(llm_draft+C, llm_draft+C_learned).

**Final selection of the loop arms:** a version the arm's policy replaced (B_unmirrored) is scored and recorded but
never selected (`select_version(..., exclude)`).

**Analyzer:** `analyze7.py` refuses to put arms of different code versions or house-rule texts in one table unless
`--allow-cross-version`, which the table then names. The headline draft-vs-LLM-direct comparison is run at one commit.

**DF-X, secondary columns** (n2s.fidelity; not DF-X terms, the version-2 endpoint is unchanged):
- `pair_mirror_nbr` and `pair_facing`, over the reference's neighbour mirror pairs (no transistor of the kind between
  them in the row): the share the candidate mirrors (any facing), and the share it mirrors with the reference's facing
  (inward / outward); with `n_pairs_nbr_ref`.
- They are reported with every mirror-related gain (R2's B', R3's selection term and mirror findings, H3.7, the R6
  table). A DF-X gain is not cited as evidence for a facing rate.
- The module doc now discloses that pair_recall is facing-free and that a mirror decision weighs on DF-X twice
  (orient_inv and pair_recall; a broken reference pair costs 5 times a lone flip).

**The mirror finding's text** (arrangecheck.finding_text; look -> fix only):
- A facing is claimed only where its dev-wide rate is at least `FACING_MIN_RATE` = 0.70 (gate+channel 72%,
  cross-coupled 91%, shared channel outward 72%). Those findings read as before.
- Below it (shared gate only 56%; one clock gate, two clocked switches, 29%: the new keys sym_inward@clock_gate,
  sym_mirrored@clock_gate, sym_mirrored@gate_channel / gate_only), a pair drawn on one side reads:
  > M1 and M2 share gate net NB and stand side by side in row 0, both gates left; designers draw such a pair as
  > mirror images (80% of 748 dev cases), facing either way (gates facing each other in 56% of 748): flip M1
  > (orient M1 gate R) or flip M2 (orient M2 gate R).
- A clock-gated pair adds "(a clock gate)" after the shared net.
- A weak pair already mirrored the other way reads:
  > ... gates facing outward: already mirror images; the facing of such a pair is not a strong convention (gates
  > facing each other in 56% of 748 dev cases), so change it only if the circuit reads better that way: flip M1 and
  > M2 (orient M1 gate R, orient M2 gate L).
- The finding list, its operations (B''s flips) and the selection term are unchanged.
- The live R3 mechanism is measured separately for mirroring (pair_mirror_nbr of the flagged pairs) and for facing
  (pair_facing).

**Decisions for the lead** (none is taken here):
- **Readability.** Every LLM-free DF-X gain (C, B', R4, W_ARRANGEMENT) costs readability significantly, and each fails
  the non-inferiority criterion pre-registered in the protocol on dev. Keep them as defaults (and accept the cost),
  or turn them off before the live dev_confirm90 run.
- **B' scope.** Limit B' to the strong relations (gate+channel, cross-coupled, shared channel). Measured on these
  flips: gate-only facing 9 of 18; clock gates 29% dev-wide.
- **Siblings.** Whether the near-duplicate cut of exemplars (sim >= 0.99) should also cover same-batch siblings
  (|id difference| <= 5). They carry R1's gain.

## 12. Merge of r7-llm into the dev branch (2026-11-18; with r7-kblocks and r7-eesch)

What the model is shown after the merge (DEV_LOG "merge of r7-llm" has the checks):
- **Shared drafting mechanics** (LLM-direct and every draft arm, the same objects): the system prompt, the deck, the
  symbol table of the circuit (`llm_direct7.symbol_table(circuit)`: role blocks and the coupling symbol for decks
  that need them; sections 7-9), the instance attributes, the .sch format and the repair messages (the gate's
  feedback, no file, unreadable file, and r7-llm's label-only repair, section 11 R3). `llm_direct7.mechanics_sha`
  hashes all of them (`mechanics_text`); before the merge it hashed the symbol table and the attributes only, which
  missed r7-llm's label-only repair round. The repair templates live in llm_direct7 (`REPAIR`, `NO_SCH`,
  `UNREADABLE`, `LABEL_ONLY_REPAIR`); prompts.py imports them, so the two arms cannot drift.
- **House rules**: 8,537 characters, rules sha caf21ea26fd8da5f (section 11 R6), unchanged by the merge.
- **Draft context** (draft arms only; defaults): brief version 2, confident prior hints, exemplars version 2
  (section 11 R5). Brief version 2 states every coupling fact of the version-1 brief word for word: the top-level
  coupled windings, a cell's windings with the coefficient resolved per instance ("not magnetically coupled" for
  ct_inductor), and the transformer structures. It does not depend on PYTHONHASHSEED.
- **Tools**: the brief tool's description is brief version 2's (no device list); SKILL.md is regenerated from it.
- **analyze7**: the house-rule check of section 11 leaves out the EEschematic arm, whose prompts carry no house
  rules. The code-version check still applies to it: a table of the EEschematic dev run (code 21070f13) beside arms
  run at a later commit needs --allow-cross-version, and the table says so.

### Merge review (design changes; DEV_LOG "Merge review of r7-llm" has the findings and numbers)
- **What the model is shown.**
  - Brief v2's switching-converter hypothesis (R8) never names a K-card winding as the power-train inductor
    (`brief2.converter_trains`). Before, on i2n-1012 (an oscillator) and i2n-1197 the brief said both "transformer
    L0, L1" and "power train ... -> L1 ..., inductor lying horizontal in 90%", while the official windings are
    vertical. The converter rates were re-learned without windings: recognition 87% (72 / 83), inductor horizontal
    92% (81 / 88). No other key moved, and the house rules are unchanged (rules sha caf21ea26fd8da5f).
  - The no-draft ablation (llm_plan / llm_loop with exemplars) shows the method's exemplar section, version 2
    (similarity >= EX_MIN_SIM, the top one transferred), not version 1. It records brief_version, exemplars_version
    and ex_min_sim, as the draft arms do.
  - A dev evaluation pair (any held-out dev pair) is never shown another held-out pair as an exemplar, nor drawn by
    C from one (`topo_sim.exemplars`, `exclude_holdout`). The pairs whose top exemplar changes: ag-2455, ag-2456
    (now ag-2451), ag-1047, ag-1077 (now none at similarity >= 0.6) and ag-3257 (now ag-3254).
- **Mechanics.** The role-block geometry the gate recovers rotated instances with is per thread
  (`xschem.using_role_blocks`, a ContextVar), not one process-wide dict. `Session.stage` and the re-staging probe
  set it, so two pairs staged at once (`--jobs 2`) no longer replace each other's.
