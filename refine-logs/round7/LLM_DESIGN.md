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
