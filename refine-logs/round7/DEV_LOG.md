# Round 7 dev log (decisions and the evidence behind them; dev split only)

## 2026-11-18: dev probe, 30 pairs (10 per tier), after the interface fixes (ENGINE_ISSUES 5-7)

Pairs: `runs/r7/dev/llm_direct.jsonl` (stratified hash sample).
- Engine arms: `scripts/r7/run7.py`, at commit 4278c61e plus the ops builder's uncommitted place/realize changes.
- LLM-direct: round-6 house rules, before fix 7, so it is a lower bound (its 3 failures were our gate's block-mapping
  defect).

| arm | success | DF-X_all | complex DF-X | crossings | bends | label F1 |
|---|---|---|---|---|---|---|
| llm_direct (Claude writes the .sch) | 27/30 | 0.580 | 0.508 | 0.9 | 11.5 | 0.55 |
| rules (round-2 engine) | 30/30 | 0.508 | 0.330 | 11.2 | 52.3 | 0.44 |
| prior (learned relations -> engine) | 30/30 | 0.592 | 0.470 | 9.6 | 48.2 | 0.44 |
| oracle (official intent -> engine) | 30/30 | 0.732 | 0.622 | 3.2 | 31.9 | 0.69 |
| vb_planner / ac_shelf / elk | 20 / 30 / 25 of 30 | 0.26 / 0.24 / 0.21 | <= 0.24 | - | - | - |

Official drawings on the same pairs (mean crossings / bends):

| tier | official | llm_direct | engine with the oracle plan |
|---|---|---|---|
| simple | 0.1 / 2.4 | 0.0 / 4.5 | 0.5 / 8.8 |
| medium | 2.8 / 13.6 | 1.5 / 13.4 | 3.5 / 30.0 |
| complex | 1.9 / 24.3 | 1.0 / 17.6 | 5.7 / 56.9 |

### Reading

1. **The engine can realise a good plan.** The oracle plan beats LLM-direct by +0.153 DF-X (paired CI
   [0.077, 0.237], 23 wins / 2 ties / 5 losses). So the bottleneck for fidelity is the plan, not the engine's
   placement. The draft -> realise design (LLM_DESIGN.md section 6) is therefore aimed at the right component: if
   Claude's draft carries intent close to the official one, candidate B can exceed LLM-direct.
2. **The learned prior is about as good as Claude drawing alone** (0.592 vs 0.580, n.s.). It is clearly better than
   the rules (+0.084).
3. **The engine's wiring is the readability gap.** Even with the official plan it draws 2-3x the official bends and
   3x the crossings on complex circuits. Claude's own drawings are at or below the official level. This is an
   engine capability to add (placement pin alignment / router bend cost / label use for long nets), not an LLM
   problem. The selection score must see it, or a cleaner draft (candidate A) loses to a busier B.
4. **Before the interface fixes, the engine failed 9 of 10 complex pairs at the gate.** The cause was the cell
   interface, not layout: undeclared pin-named nets drawn as ports, and a bulk-only VDD with no port. The old numbers
   are in `runs/r7/dev/_superseded_pre_portfix/` and are not used.

### Decisions

- Build and run the draft arms (`llm_draft`, `llm_draft_loop`, `draft_plan_only`, `draft_only`) on these 30 pairs.
  `draft_plan_only` vs `oracle` measures how much of the official intent Claude's draft carries.
  `draft_plan_only` vs `draft_only` measures what the engine adds to or takes from Claude's drawing.
- Engine readability (bends / crossings) is the next engineering item, after the ops builder releases
  `place.py` / `realize.py`. Gate:
  - exactness stays 30/30;
  - DF-X does not drop by more than 0.02 on any type;
  - bends and crossings go down for rules, prior and oracle alike.
- Re-run llm_direct with the round-7 house rules (the same text our method gets) at the frozen code.

## 2026-11-18: LLM-direct (Claude writes the .sch) on dev_confirm90, round-7 house rules, live

Run: `scripts/r7/run_direct.py --split dev --ids <dev_confirm90> --jobs 3` -> `runs/r7/dev/llm_direct.jsonl`
(code 70299bc6 + uncommitted pinned-placement work, which this arm does not use; house rules sha d8366a9d).
The 30-pair probe numbers above (round-6 house rules) are superseded: moved to `runs/r7/dev/_superseded_r6rules/`.

| tier | n | success | DF-X_all | crossings | bends | label F1 | time s | calls |
|---|---|---|---|---|---|---|---|---|
| all | 90 | 89/90 | 0.622 | 0.29 | 10.2 | 0.67 | 168 | 1.30 |
| simple | 30 | 30/30 | 0.690 | 0.17 | 4.3 | 0.58 | 53 | 1.20 |
| medium | 30 | 29/30 | 0.646 | 0.55 | 10.9 | 0.76 | 124 | 1.23 |
| complex | 30 | 30/30 | 0.529 | 0.17 | 15.3 | 0.67 | 328 | 1.47 |

- The one failure (ag-748) was our gate's hierarchical writer dropping a cell instance parameter (ENGINE_ISSUES 11),
  not Claude's error: re-staged under the fixed gate, its first drawing is deliverable with DF-X 0.849. Corrected:
  90/90, DF-X_all 0.631. The record is left as run (one code version per table); the arm is re-run at the freeze.
- On the 30 probe pairs: 0.628 with the round-7 house rules vs 0.580 with the round-6 rules (13 wins / 12 losses;
  part of the difference is the gate's block-mapping fix, ENGINE_ISSUES 7).
- Weakest types: switched capacitor 0.46 (3 pairs), comparator 0.48, power 0.53, data converter 0.56. Strongest:
  current mirror 0.73, logic 0.74, small-signal model 0.74.
- Claude's drawings are already more readable than the official ones on crossings (0.29 vs about 1.6) with
  similar bends; what it misses is the official arrangement (row/col ARI 0.47/0.51, pair recall 0.60).

## 2026-11-18: pinned placement (engine capability), after adversarial review

The 30-pair dev probe showed the engine could not keep a given arrangement: the official drawing's own plan (oracle)
reached only 0.735 DF-X, and Claude's draft re-realised by the engine (candidate B) kept 0.757 of the draft. Cause:
plan rows / columns are soft targets that lose to structural placement terms (W_PLAN 6 vs W_ORDER 60, W_SYM 40).
This is the "engine cannot realise a correct plan" case, so the capability was added (`src/n2s/pinplace.py`;
LLM_DESIGN.md section 6 has the design). Review: 20 findings (2 high), all handled; unpinned drawings are
byte-identical to before (90 dev references + 30 drafts).

| probe30, xschem gate | deliverable | DF-X vs official | complex | vs the draft | crossings | bends |
|---|---|---|---|---|---|---|
| oracle (soft) | 30/30 | 0.735 | 0.622 | - | 3.3 | 32.1 |
| oracle_pin | 30/30 | 0.942 | 0.954 | - | 2.6 | 25.4 |
| B (soft) | 30/30 | 0.559 | 0.354 | 0.757 | 1.4 | 23.1 |
| B pinned | 30/30 | 0.633 | 0.513 | 0.969 | 0.8 | 18.1 |

- oracle_pin - oracle: +0.207 (CI +/-0.060), 27 wins / 3 ties / 0 losses. B pinned - B soft: +0.074 vs official
  (20 / 6 / 4), +0.212 vs the draft (24 / 6 / 0).
- Engine-only pinned oracle on all 90 dev_confirm90 pairs: rung 0 on 86, rung 1 on 4, DF-X 0.940, row/col
  adherence 0.996 / 0.992, port side 1.000, max 11.6 s per pair.
- Reading: the engine's ceiling given the right arrangement is about 0.94 DF-X; Claude's drafts reach about 0.63.
  The remaining gap is layout judgement (what to put where), which the brief, exemplars and look -> fix address.
- Decision: candidate B uses pinned placement (drivers: `plan_from_drawing(..., pin=True)`, drawn with
  `draw_plan {"from": "v<draft>"}`); `oracle_pin` is a run7 diagnostic arm next to `oracle`.

## 2026-11-18: live pilot of the draft method on the 30-pair probe (code 7a431180, before the readability work)

Run: `scripts/r7/run_studio.py --split dev --arm llm_draft_loop --ids <dev_probe30> --jobs 2`, with the derived arms
(`draft_only`, `draft_plan_only`, `llm_draft` @llm_draft_loop). Draft prompt: brief + house rules + prior proposal +
3 exemplars. Compared with LLM-direct (round-7 house rules, no context) on the same pairs; all arms 30/30 deliverable.

| arm | DF-X_all | simple | medium | complex | crossings | bends | util | calls |
|---|---|---|---|---|---|---|---|---|
| llm_direct (no context) | 0.628 | 0.745 | 0.652 | 0.487 | 0.37 | 10.3 | 0.18 | 1.23 |
| draft_only (A: the draft with context) | 0.647 | 0.747 | 0.697 | 0.496 | 0.30 | 10.1 | 0.17 | 1.20 |
| draft_plan_only (B: the draft pinned) | 0.655 | 0.749 | 0.699 | 0.517 | 0.57 | 14.2 | 0.10 | 1.20 |
| llm_draft (A or B, learned selection) | 0.646 | 0.740 | 0.697 | 0.499 | 0.33 | 10.5 | 0.15 | 1.20 |
| llm_draft_loop (+ look -> fix) | 0.644 | 0.740 | 0.694 | 0.499 | 0.33 | 10.5 | 0.15 | 2.37 |

Paired vs llm_direct: draft_only +0.019 [-0.014, 0.053] (14/3/13); B +0.027 [-0.004, 0.058] (16/4/10);
llm_draft_loop +0.017 [-0.015, 0.048].

Reading:
1. **Context helps the draft only a little** (+0.019, n.s.; medium +0.045). Claude's arrangement is about the same
   with or without the brief, prior proposal and exemplars, so the information is either not used or not what is
   missing. The layout-judgement diagnosis (in progress) measures which.
2. **B is the most faithful candidate but the least readable** (bends 14.2 vs 10.1, crossings 0.57 vs 0.30, util
   0.10 vs 0.17): the engine's wiring, spacing and port tails cost readability; this is what the readability work
   (READABILITY_SPEC.md) addresses.
3. **Selection picks A 24/30** (B 6/30); mean o2 regret 0.018 (12 pairs > 0.01). The score prefers A's compactness
   and B's drawcheck findings count against it, so it partly encodes the same readability gap.
4. **Look -> fix changes nothing measurable**: 19/30 pairs accept the drawing without operations; the other 11
   apply 1-18 operations, all local presentation fixes (text collisions, label overlaps: `move` by 40 px), never
   an arrangement change. DF-X -0.002. Claude judges its own drawing by readability, and by readability it is
   already fine; nothing in its feedback tells it the arrangement differs from the professional convention.
Decision: the loop as built is presentation polish, not an LLM contribution to the arrangement. Redesign after the
diagnosis (what feedback or knowledge would change the arrangement), and re-measure after the engine readability
changes (B's readability, selection).

## 2026-11-18: live knob ablations of the draft's context on the 30-pair probe (code b0577d19)

Run: `scripts/r7/run_studio.py --split dev --arm draft_only,draft_only-noprior,draft_only-noex,draft_only-nobrief,
draft_only-norules --ids <dev_probe30> --jobs 2` (one live draft per pair and arm; `draft_only` replays the pilot's
draft from the cache; every other arm is a fresh sample). Each knob removes one section of the draft request; the
request is otherwise byte-identical. 30/30 deliverable in every arm, no infrastructure failures. DF-X v1 (before
the R0 metric fix). Paired differences vs `draft_only` (the full context: brief + house rules + prior hints +
exemplars):

| removed | DF-X_all | diff | 95% CI | W/T/L | Wilcoxon p | simple | medium | complex |
|---|---|---|---|---|---|---|---|---|
| nothing (draft_only) | 0.647 | | | | | | | |
| prior hints (-noprior) | 0.644 | -0.003 | [-0.030, +0.026] | 11/5/14 | 0.69 | +0.019 | -0.026 | -0.001 |
| exemplars (-noex) | 0.615 | -0.031 | [-0.071, +0.003] | 10/2/18 | 0.13 | -0.062 | -0.038 | +0.006 |
| brief (-nobrief) | 0.681 | **+0.034** | [+0.006, +0.062] | 19/5/6 | 0.009 | +0.066 | +0.039 | -0.003 |
| house rules (-norules) | 0.613 | **-0.033** | [-0.064, -0.004] | 9/2/19 | 0.034 | +0.007 | -0.062 | -0.045 |
| all context (llm_direct) | 0.628 | -0.019 | [-0.053, +0.014] | 13/3/14 | 0.46 | -0.002 | -0.046 | -0.009 |

Terms (mean over the 30 pairs):

| arm | row_ari | col_ari | orient_inv | pair_recall | port_side | label_f1 | crossings | bends | util |
|---|---|---|---|---|---|---|---|---|---|
| draft_only | 0.479 | 0.592 | 0.760 | 0.523 | 0.769 | 0.574 | 0.30 | 10.1 | 0.172 |
| -noprior | 0.503 | 0.603 | 0.762 | 0.481 | 0.753 | 0.564 | 0.27 | 9.8 | 0.169 |
| -noex | 0.478 | 0.538 | 0.737 | 0.465 | 0.766 | 0.565 | 0.17 | 12.8 | 0.174 |
| -nobrief | 0.570 | 0.621 | 0.790 | 0.597 | 0.763 | 0.618 | 0.30 | 13.1 | 0.160 |
| -norules | 0.547 | 0.563 | 0.770 | 0.333 | 0.705 | 0.479 | 0.00 | 6.3 | 0.141 |

Reading (component verdicts; the project rule is that a component whose removal does not hurt must be redesigned):
1. **Brief: harmful as designed.** Removing it improves every arrangement term (rows +0.091, mirror pairs +0.074,
   orientation +0.030, labels +0.044), on simple and medium circuits; complex is flat. It costs readability nothing
   it gains back (bends 10.1 -> 13.1 without it). Redesign: the r7-llm workflow's R5 step now diagnoses which brief
   statements pull drafts away from official drawings (per pair, and per claim against the official dev drawings)
   and rewrites it; the old brief stays as knob -briefv1 for the live re-check.
2. **House rules: useful.** Removing them loses mirror pairs (0.523 -> 0.333), port sides and labels; medium and
   complex lose 0.05-0.06. But they also hold rows away from the official ones (row_ari 0.479 with, 0.547 without),
   so some row/grouping rules disagree with how official drawings are drawn: the R6 batch checks each rule against
   its measured dev rate.
3. **Exemplars: useful** (-0.031, the CI touches 0; simple -0.062, medium -0.038): they carry tau_y, columns and
   mirror pairs. R5 keeps them and shows the close exemplar's arrangement transferred onto the query's devices.
4. **Prior hints: no effect.** Pruned to the confident relations (p >= 0.85) in R5; old hints as knob -hintsv1.
5. The full context beats no context by only +0.019 because the brief cancels the exemplars and house rules.
Next: live check of the redesigned context on the probe (new vs -briefv1 vs -nobrief), then the 90-pair
confirmation of every arm at one commit.

Sampling noise (from the near-null knob -noprior, whose mean effect is -0.003): the per-pair paired difference has
SD 0.081 (simple 0.085, medium 0.087, complex 0.072), i.e. a single draft's DF-X varies by about 0.057 between
samples. A paired mean over 30 pairs has SE about 0.015 (effects below about 0.03 are not resolvable on the probe);
over the 90 confirmation pairs about 0.009. Live decisions on smaller effects are therefore taken on dev_confirm90.

Context on the same 30 pairs (exploration; the engine arms ran at earlier commits, hence --allow-mixed): engine with
house rules 0.508 (bends 52, crossings 11.2), engine with the learned prior 0.592 (bends 48, crossings 9.6), official
drawing's own intent through the engine (oracle) 0.732, ELK 0.207, analog-canvas shelf 0.237, virtuoso-bridge planner
0.259. Claude's draft (0.647; 0.681 without the brief) is +0.055 to +0.089 over the best LLM-free engine arm and far
more readable (bends 10-13, crossings 0.3); LLM-direct 0.628. The LLM's arrangement judgement is the main source of
fidelity over the engine; the engine's readability is what the readability branch addresses.
