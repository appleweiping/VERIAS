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
