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

## 2026-11-18: EEschematic as a round-7 baseline arm (branch r7-eesch; offline, no model call)

What: the EEschematic re-implementation (round 2) now runs under the same conditions as our arms. Details, coverage and
cost are in BASELINES.md, "EEschematic on the round-7 harness".
- Model access: every call goes through the round-7 model layer, with the same model profile, replay cache, ledger
  and infrastructure-error policy as run_direct.
  - The call structure, prompts, images (bytes, read by Claude Code as files), temperatures and per-call sample
    identity are kept.
  - The round-6 chat path is unchanged; `tests/test_eeschematic_offline.py` is green.
- Gate: EEschematic's own symbol geometry is kept through generated xschem symbols, because its pin model does not fit
  the house symbols. Ports are added as for ELK (`ensure_ports`). Its wiring is never repaired.
- Hierarchical decks: flattened, as the original reads them. The drawing keeps no cell, and DF-X's name map covers the
  top-level devices only.
- Runner: `scripts/r7/run_eesch.py`, with the run_direct conventions (`--split`, `--ids` / `--subset`, `--jobs`,
  `--resume`, `--allow-dirty`). It adds `--max-calls` (default 150). VCoT caps: 10 placement rounds, 20 wiring rounds
  as 4 x 5.

Evidence (offline):
- A scripted model drives two dev decks (ag-52, ag-217) through the real xschem gate: both deliverable, 7 calls each.
- A second run replays all 14 calls from the cache.
- A scripted timeout marks the record infra_error, and `--resume` re-runs only that pair.
- The notebook OTA replay through the new adapter gives the round-2 schema exactly.

Coverage: EEschematic can express 28 of the dev_probe30 pairs and 74 of dev_confirm90. The other 16 have controlled
sources, switches, a JFET, or behavioural / macro-model sub-circuits; they fail without a model call.

Cost estimate (from round 6b's EEschematic ledger: 32.7 answered calls and 27.4 s per call; calls grow with circuit
size; 2 jobs):

| set | calls | model hours | wall hours |
|---|---|---|---|
| dev_probe30 | ~1,330 | ~10 | ~5 |
| dev_confirm90 | ~3,440 | ~26 | ~13 |
| test_ablation (150) | ~5,540 | ~42 | ~21 |

That is about 47 calls per dev pair, against 1.4 for LLM-direct.

Next: live 2-pair smoke, then dev_probe30 (commands in BASELINES.md).

## 2026-11-18: EEschematic arm, review fixes (branch r7-eesch; offline, no model call)

A review of the EEschematic port reported 21 items; merged duplicates leave 17 findings. Each was reproduced offline
with scripted models and the real xschem gate, or confirmed by reading the code. None was refuted. The full table is
in BASELINES.md, "Review of the port".

Defects that changed outcomes (fixed by cause, each with a regression test):
- **A port stub could close a net EEschematic left open.** The wires carry the net their pins reach, so both pieces
  of a split net had the same label, and `ensure_ports`' label check let a stub run from one piece onto the other.
  Reproduced: deck `R1 A OUT`, `R2 OUT B`, an OUT wire stopping 2-3 grid short of R1; deliverable before the fix.
  - Fix: `engine7.ensure_ports(accept=)`, an additive hook. The EEschematic arm passes a connectivity guard: a stub
    may touch only its own pin's connected group, as xschem joins wires, pins and labels.
  - After the fix the gate reports "source net OUT is split"; a wire that does reach R1 stays deliverable.
- **Duplicate glyphs were silently dropped.** The drawing kept one device per name. Reproduced on ag-52 (`MXM3` placed
  twice: deliverable) and on lt_RC_lowpass_step_response (the model's `Vn1` plus the source column's `vn1`).
  - Fix: extra glyphs are drawn as `<name>~ee<k>`, and the gate reports the extra device.
- **A wrong FET polarity failed as "gate error" with nothing staged.** Fix: the device is written as EEschematic drew
  it, and the gate reports `XM3: kind pmos drawn as nmos`. The test helper's grid model typed every PMOS as nFET
  (it looked for "pfet" in a netlist that says PMOS); fixed.
- **Claude Code's `error_max_turns` was retried as infrastructure,** and the pair was then dropped from every arm's
  tables. It is now the model's failure: answered, not retried, the step fails, the pipeline goes on. Our arms'
  drivers still treat it as infrastructure; neither round 6b's 5,543 calls nor the round-7 dev ledgers contain one
  (open issue: align the drivers).
- **A flat drawing of a hierarchical deck still had every cell drawn by our engine** (its failure would fail the pair;
  the cells were copied to `final/`, and their K cards were counted as the arm's coupling completions).
  - Fix: `Session.stage` writes a drawing that instantiates no sub-circuit of the deck flat.
  - `couplings_added` is now the top-level completions plus the flattened K cards.
- **A failed VCoT render let the loops run without a picture.** Fix: `render_png` (cairosvg, no draw.io fallback), a
  start-up check, and a failed render stops the pair as an infrastructure failure.
- **No pair selection ran the whole split** (2,681 dev pairs). A selection is now required.

Decisions (pre-registered before any EEschematic run):
- **I sources are not expressible.** The verbatim placement prompt says to ignore them, the source column draws only V
  sources, and round 6b placed 0 of 4 with the same model. Expressible pairs: dev_probe30 28 -> 22, dev_confirm90
  74 -> 58.
- **The arm is exempt from the protocol's 5-call cap** (protocol, Budget, updated). A matched-budget row
  `eeschematic+calls5` replays the full run's first 5 calls from the cache.
- **Hierarchical pairs are reported apart.** On the 12 expressible hierarchical dev_confirm90 pairs, DF-X scores
  0.75-0.97 of the reference's devices but only 0.17-0.89 of the drawn ones. analyze7 now splits every table
  hierarchical vs flat (the protocol required it, and analyze7 did not do it) and reports scored-device shares; the
  records carry `hierarchical_flat` and `df_scope`.
- **Device scope.** 4 of the 22 expressible probe pairs (9 of 58 in dev_confirm90) use only the release's device kinds;
  the rest depend on our R/C/L/D/BJT extension. Records carry `device_scope`, and analyze7 tabulates by it.
- **Ports come from our heuristic** (documented; `df_x_without_port_terms` in every record). The extension devices'
  symbol geometry is ours (a documented deviation from house symbols).

Cost estimate after the I-source rule (round-6b basis, 2 jobs):

| set | expressible | calls | model hours | wall hours |
|---|---|---|---|---|
| dev_probe30 | 22 | ~1,110 | ~8.5 | ~4.3 |
| dev_confirm90 | 58 | ~2,790 | ~21 | ~11 |
| test_ablation (150) | ~98 | ~4,770 | ~36 | ~18 |

Tests: `tests/round7` 528 passed, 1 expected failure; `tests/test_eeschematic_offline.py` 11 passed;
`tests/round7/test_eeschematic7.py` has 24 tests (15 new).

Next: live 2-pair smoke (`--ids ar-2052,ag-972`), then dev_probe30, then the matched-budget replay (commands in
BASELINES.md).

## 2026-11-18: R0, DF-X version 2 (two metric artefacts removed); existing dev records re-scored offline

Change: `src/n2s/fidelity.py`, `DFX_VERSION = 2`. Orientation ignores a switch's control pins (cp, cn), and label_f1
is undefined when the reference has no label nets. Version 1 is carried alongside (`DF_X_v1`). The endpoint
definition is in EXPERIMENT_PROTOCOL.md (Endpoints), and the design is in LLM_DESIGN.md section 7.

Re-score (no model calls):
`scripts/r7/rescore_dfx.py --split dev --src <live checkout>/runs/r7 --arms <all below> --summary results/r7/dfx_v2_rescore.json`
- Each record's drawing is read back from its saved version: found by the delivered file's sha, or for LLM-direct
  by `scored_version`.
- The recomputed version 1 equals the record's DF-X on **427 of 427** records.
- Re-scored records are in `runs/r7_dfx2/dev/` (local, not committed); `analyze7.py --root runs/r7_dfx2 --dfx 2`
  tabulates them.

| arm (records) | n | DF-X_all v1 | v2 | shift [95% CI] | pairs up / down | pairs touched: empty ref labels / switch |
|---|---|---|---|---|---|---|
| llm_direct (dev_confirm90) | 90 | 0.622 | 0.634 | +0.012 [+0.006, +0.020] | 14 / 0 | 10 / 4 |
| llm_direct, its probe30 pairs | 30 | 0.628 | 0.644 | +0.016 [+0.004, +0.032] | 5 / 0 | 5 / 0 |
| draft_only@llm_draft_loop (A) | 30 | 0.647 | 0.665 | +0.019 [+0.004, +0.035] | 5 / 0 | 5 / 0 |
| draft_plan_only@llm_draft_loop (B) | 30 | 0.655 | 0.680 | +0.026 [+0.010, +0.044] | 7 / 0 | 7 / 0 |
| llm_draft@llm_draft_loop | 30 | 0.646 | 0.668 | +0.022 [+0.007, +0.039] | 6 / 0 | 6 / 0 |
| llm_draft_loop | 30 | 0.645 | 0.666 | +0.022 [+0.007, +0.039] | 6 / 0 | 6 / 0 |
| rules | 30 | 0.508 | 0.525 | +0.017 [+0.006, +0.029] | 7 / 0 | 7 / 0 |
| prior | 30 | 0.592 | 0.610 | +0.018 [+0.007, +0.030] | 7 / 0 | 7 / 0 |
| oracle | 30 | 0.732 | 0.757 | +0.024 [+0.010, +0.041] | 7 / 0 | 7 / 0 |
| elk | 30 | 0.207 | 0.215 | +0.008 [+0.003, +0.013] | 7 / 0 | 7 / 0 |
| vb_planner | 30 | 0.259 | 0.267 | +0.008 [+0.001, +0.015] | 5 / 0 | 7 / 0 (2 are failures, 0 both ways) |
| ac_shelf | 30 | 0.237 | 0.243 | +0.007 [+0.003, +0.011] | 7 / 0 | 7 / 0 |
| draft_only (standalone, live run; 30 records at read time) | 30 | 0.647 | 0.665 | +0.019 | 5 / 0 | 5 / 0 |
| draft_only-noprior (live run; 7 records at read time) | 7 | 0.564 | 0.564 | 0 | 0 / 0 | 0 / 0 |

Where the shift falls:
- **LLM-direct, by type (n):**
  - switched capacitor (3): +0.059, 0.463 -> 0.522. This is the switch artefact: i2n-810 0.515 -> 0.622, i2n-2032
    0.570 -> 0.606, i2n-1880 0.305 -> 0.339. The fourth switch pair is ag-1157 (oscillator, +0.009).
  - amplifier (14): +0.042 [+0.016, +0.070], 0.677 -> 0.720; 6 of the empty-reference pairs.
  - small-signal (3): +0.046.
  - logic (5): +0.029.
  - filter, oscillator, power: <= +0.003.
  - Every other type: 0.
- **LLM-direct, by tier:** simple +0.025 [+0.009, +0.044], medium +0.008, complex +0.005.
- **LLM-direct, by source:** analoggenie +0.000 (42), analogretriever +0.025 (23), image2net +0.016 (17),
  amsnet +0.063 (4).
- **The probe30 arms:**
  - 7 pairs have no reference label nets: ar-2393, ar-3529, ar-4369 and ar-510 (amplifier), ar-3941 (small-signal),
    ar-4585 (logic), i2n-1347 (power).
  - The probe has no switch pair, so in the existing records only LLM-direct's 90 pairs see the switch change.
  - Engine arms gain mostly on simple pairs: rules +0.033, oracle +0.044.

Paired comparisons (DF-X_all, failures 0; bootstrap 95% CI; wins / ties / losses), v1 -> v2:

| comparison (probe30) | v1 | v2 |
|---|---|---|
| draft_only - llm_direct | +0.019 [-0.014, 0.053] 14/3/13 | +0.021 [-0.013, 0.057] 14/3/13 |
| draft_plan_only - llm_direct | +0.027 [-0.004, 0.058] 16/4/10 | +0.036 [+0.005, 0.069] 18/4/8 |
| llm_draft - llm_direct | +0.018 [-0.015, 0.051] 14/3/13 | +0.023 [-0.011, 0.058] 15/3/12 |
| llm_draft_loop - llm_direct | +0.017 [-0.015, 0.048] 14/3/13 | +0.022 [-0.011, 0.056] 15/3/12 |
| prior - rules | +0.085 [0.046, 0.124] 23/1/6 | +0.085 [0.046, 0.124] 23/1/6 |
| oracle - rules | +0.225 [0.174, 0.277] 27/1/2 | +0.232 [0.180, 0.287] 27/1/2 |
| llm_direct - rules | +0.120 [0.077, 0.162] 25/0/5 | +0.119 [0.077, 0.161] 25/0/5 |
| elk / vb_planner / ac_shelf - rules | -0.300 / -0.249 / -0.271 | -0.310 / -0.258 / -0.281 |

Oracle selection (o2, re-scored per candidate): regret of llm_draft 0.0165 -> 0.0144 and of llm_draft_loop 0.0176
-> 0.0162. The best candidate changes in 1 and 2 pairs.

Twin-transcription ceiling (`scripts/r7/validate_metrics.py`; the round-6 annotation vs the Gallery redraw of the
same figure; 89 dev twins, 31 matched, all AnalogGenie):
- DF-X 0.785 -> **0.801** (median 0.833 -> 0.839).
- label_f1 0.472 (n=31) -> 0.542 (n=27): 4 Gallery drawings have no label nets. Those 4 twins move 0.821 -> 0.958,
  0.640 -> 0.747, 0.620 -> 0.709 and 0.833 -> 1.000.
- Orientation is unchanged (no switch among the twins).
- Metric sanity on 300 dev pairs: self 1.0 and mirror 0.943 are unchanged. Content-free 0.274 -> 0.280, random
  0.228 -> 0.234, VB planner 0.331 -> 0.343, AC shelf 0.268 -> 0.277.
- Version 1 reproduces the first validation exactly except AC shelf port_side 0.599 -> 0.600. That is drift in the
  baseline's drawing since that commit; port_side is the same in both versions.

Reading:
1. **This is a metric correction, not an improvement**, and it was decided from dev records (the lens), before any
   val or test read. Every arm goes up and no pair goes down. On the affected pairs, the shift grows with the arm's
   level: dropping a 0 from an eight-term mean raises it by one seventh of the remaining mean. So stronger arms
   gain a little more, and the spread between arms widens slightly (by at most 0.009 in a paired difference).
2. **Version 1 was asymmetric between arms.**
   - On ar-4585 and ar-510, LLM-direct and the draft A drew no label net, so the term was already dropped for them.
   - B drew a rail as per-piece markers (VCC on ar-4585, 0 on ar-510), which counts as a label net, so it got 0.
     The rules and oracle drawings also label the ports of ar-510.
   - Version 2 treats both the same. B gains +0.108 and +0.101 on those two pairs, i.e. +0.007 of the +0.009 by
     which B - LLM-direct grows (+0.027 -> +0.036).
   - It is a single probe30 comparison, so the CI that now excludes 0 is not a decision (LLM_SPEC detection
     limits).
3. **What version 2 no longer sees:** labels drawn where the official drawing has none. They stay visible in the
   labels and markers ratios and in the selection's label-excess term.
4. **Headroom framing:** quote the twin ceiling 0.801 (version 2) next to every headline number, not the oracle_pin
   0.94.

Open (a lead decision before the freeze): controlled sources are the same artefact. 176 of 177 dev official vccs
and vcvs are drawn with 2 pins (vccs 164, vcvs 12; one vcvs has 4), while our symbol has 4. Under version 2 they
still never agree on orientation. In dev_confirm90 this touches 2 pairs: ar-10 (vccs) 0.575 -> 0.591 and ar-3941
(vcvs) 0.972 -> 1.000, i.e. +0.0005 over the 90. It is not included, because R0 named switches only. Including
it is a one-entry change (`CONTROL_PINS`), and it would matter for small-signal test pairs.

## 2026-11-18: R1, the exemplar-transfer candidate C (LLM-free), offline at code 3c4223b6

No model calls were made:
- Every model reply came from a read-only copy of the replay cache (`--cache-mode read`); there were 0 misses and 0
  infra errors.
- The other runs are LLM-free.
- At most 2 workers, `N2S_CPSAT_WORKERS=1`.
- Outputs are in `runs/r1/` (local, not committed). The tables come from `scripts/r7/analyze_c.py`, and the summary
  is `results/r7/r1_exemplar_c.json`.

Runs, all on the dev split:

| run | arm (run_studio unless noted) | pairs | what it gives |
|---|---|---|---|
| (a) | `llm_draft-noprior-nobrief-noex` (replays LLM-direct's byte-identical requests) | dev_confirm90 | A = LLM-direct's draft (DF-X v1 equal to the LLM-direct record on 90/90), B = claude_pin, C |
| (b) | `llm_draft` (replays the pilot's requests: brief, house rules, hints, 3 exemplars) | probe30 | A and B byte-identical to the pilot on 30/30, then C |
| (c) | `exemplar_copy` | dev_confirm90 | the LLM-free arm |
| (d) | `scripts/r7/exemplar_c_offline.py --prototype` | dev_confirm90 | C at every similarity |

All values are DF-X version 2 unless marked v1. CIs are paired bootstrap 95%; W/T/L means wins / ties / losses.

**(a) claude_pin vs the gated copy, 90 pairs.**
- C passed the gate on 41/90 pairs, all 41 deliverable.
- claude_pin is missing on 2 pairs, which use the draft itself: B was drawn but is not deliverable on i2n-2188
  and lt_Notch_and_band_suppress_filters.

| comparison | n | a | b | b - a [95% CI] W/T/L |
|---|---|---|---|---|
| gated rule (C, else claude_pin) - claude_pin | 90 | 0.654 | 0.688 | +0.034 [+0.009, +0.063] 22/50/18 |
| the same, v1 | 90 | 0.640 | 0.674 | +0.034 [+0.010, +0.062] 22/50/18 |
| C - claude_pin, the 41 C pairs | 41 | 0.628 | 0.703 | +0.076 [+0.021, +0.138] 22/1/18 |
| the same, v1 | 41 | 0.609 | 0.684 | +0.075 [+0.023, +0.133] 22/1/18 |
| claude_pin - LLM-direct draft | 90 | 0.644 | 0.654 | +0.010 [+0.004, +0.017] 37/37/16 |
| gated rule - LLM-direct draft | 90 | 0.644 | 0.688 | +0.045 [+0.019, +0.075] 47/18/25 |

- **Rank tests (added, r7-llm review):** the gated rule's +0.034 has Wilcoxon p 0.064 and sign p 0.64 (22 W / 18 L);
  without its top 3 pairs it is +0.017 [-0.001, +0.038], without the top 5 +0.009 [-0.008, +0.026]; the threshold
  chosen by 2-fold cross-validation gives +0.028 (5-95%: +0.018 to +0.035). Not significant under the rule of the
  "r7-llm review fixes" entry, which also splits the gain by the id distance of query and exemplar (siblings).
- **Reproduction:** the v1 numbers reproduce the lens (LLM_SPEC R1) exactly. That covers the 0.640 -> 0.674 rule,
  and +0.075 [+0.022, +0.134] with 22 wins / 18 losses at sim >= 0.6. So the port, the Session gate and the
  sanitised plan change nothing.
- **In the same run:**
  - prefer_c without the prior gives 0.686.
  - The learned score over A, B and C, without the prior, gives 0.648 and picks C on 4 of the 41 pairs.

By group, the gated rule minus claude_pin over all pairs of the group (n / with C):
- **Tier:**
  - simple +0.046 [-0.019, +0.123] (30/15);
  - medium +0.027 [+0.004, +0.057] (30/11);
  - complex +0.030 [-0.003, +0.066] (30/15).
- **Type:**
  - power +0.070 [+0.005, +0.153] (17/14);
  - reference_bias +0.130 [+0.063, +0.196] (9/6);
  - data_converter +0.156 [-0.024, +0.343] (5/5);
  - filter +0.151 (5/2);
  - amplifier -0.030 [-0.070, +0.009] (14/8; C pairs 2 W / 6 L);
  - logic -0.060 (5/2);
  - small-signal -0.019 (3/1);
  - comparator -0.001 (8/2).
  - Oscillator, rf, switched-capacitor and other have no C.
- **Source of the query:**
  - analoggenie +0.074 [+0.036, +0.117] (42/27);
  - analogretriever +0.013 [-0.040, +0.086] (23/11);
  - amsnet -0.083 [-0.157, -0.021] (4/3);
  - image2net, ltspice and circuitthink have no C (17/3/1).
- **Query source -> exemplar source, C vs claude_pin:**
  - analoggenie -> analoggenie +0.116 (18 W / 9 L, n=27);
  - analogretriever -> analogretriever +0.064 (3 W / 4 L, n=8);
  - amsnet -> analoggenie -0.138 (0/2);
  - amsnet -> image2net -0.056 (0/1);
  - analogretriever -> analoggenie -0.038 (1/1);
  - analogretriever -> amsnet -0.127 (0/1).
  - So the gain is AnalogGenie style, as the spec warned.

**Threshold sensitivity** (from (d): C at every similarity, coverage >= 0.5; its C is the same file as (a)'s on
41/41). The threshold stays 0.6. It was chosen on these 90 pairs, so 0.6 being the best row is in-sample. It is
confirmed on val, not re-tuned here.

| sim >= | pairs with C | rule | rule - claude_pin [95% CI] W/T/L | rule (v1) | C pairs: claude_pin -> C (W/L) |
|---|---|---|---|---|---|
| 0.50 | 50 | 0.680 | +0.026 [-0.003, +0.058] 24/41/25 | 0.666 | 0.627 -> 0.675 (24/25) |
| 0.55 | 46 | 0.684 | +0.030 [+0.003, +0.060] 23/45/22 | 0.670 | 0.626 -> 0.685 (23/22) |
| 0.60 | 41 | 0.688 | +0.034 [+0.009, +0.063] 22/50/18 | 0.674 | 0.628 -> 0.703 (22/18) |
| 0.65 | 29 | 0.681 | +0.027 [+0.008, +0.049] 17/62/11 | 0.666 | 0.609 -> 0.691 (17/11) |
| 0.70 | 22 | 0.678 | +0.025 [+0.007, +0.046] 13/69/8 | 0.664 | 0.569 -> 0.670 (13/8) |

- Below sim 0.55 (n=40), C loses 38 and wins 2 (0.448 vs 0.684).
- The matcher's coherence step changes the device map on 9 of the 90 transfers, all at sim 0.30-0.51 (below the
  gate). There, C with the step minus C with the prototype's map is +0.004 [-0.013, +0.021] (5 W / 3 L).
  Inside the gate it changed nothing on dev90.

**(b) The probe30 pilot drafts: llm_draft vs llm_draft + C** (n=30; C on 21 pairs)

| arm | DF-X | o2 best | o2 regret | regret > 0.01 | picks C | picks A / B |
|---|---|---|---|---|---|---|
| llm_draft (A / B, learned) | 0.668 | 0.682 (A, B) | 0.0144 | 11 | - | 24 / 6 |
| llm_draft+C (prefer_c) | 0.660 | 0.717 (A, B, C) | 0.0564 | 17 | 21 | 7 / 2 |
| llm_draft+C_learned | 0.674 | 0.717 (A, B, C) | 0.0428 | 13 | 3 | 22 / 5 |

Paired comparisons:
- prefer_c - llm_draft: -0.007 [-0.053, +0.043] 8/9/13.
- learned - llm_draft: +0.006 [-0.005, +0.022] 2/27/1.
- prefer_c - learned: -0.014 [-0.056, +0.034].
- o2 over A, B, C minus o2 over A, B: +0.035 [+0.009, +0.068] 7/23/0.
- llm_draft 0.668 equals the pilot's re-scored llm_draft (R0 entry).

By group, llm_draft -> prefer_c / learned:
- **Tier:**
  - simple 0.777 -> 0.738 / 0.784;
  - medium 0.719 -> 0.723 / 0.719;
  - complex 0.506 -> 0.520 / 0.518.
- **Type:**
  - power (12, 10 with C) 0.517 -> 0.564 / 0.527;
  - reference_bias (4/2) 0.699 -> 0.761 / 0.699;
  - amplifier (7/6) 0.803 -> 0.700 / 0.814;
  - logic (1) 0.822 -> 0.592;
  - small-signal (1) 0.972 -> 0.917.
- **Source:**
  - analoggenie (15/13) 0.545 -> 0.598 / 0.553 (7 W / 6 L);
  - analogretriever (8/7) 0.838 -> 0.749 / 0.848 (1 W / 6 L);
  - amsnet (2/1) 0.733 -> 0.587.

Why C gains in (a) but not in (b), on the 21 C pairs:

| draft | A | B | C |
|---|---|---|---|
| no context, LLM-direct (from (a)) | 0.620 | 0.627 (claude_pin) | 0.644 |
| pilot draft with context | 0.651 | 0.668 | 0.644 (the same C) |

- C is the same drawing in both runs.
- Context lifts Claude's drafts past C on these pairs. The draft's exemplar context and C carry overlapping
  information.
- Across the full probe30, (a)'s gated rule is 0.665 against claude_pin 0.653: +0.012, where the spec expected
  +0.013 (v1).

**Readability** (pairs with C deliverable; crossings / bends / util):

| run | n | A | B | C |
|---|---|---|---|---|
| (a) | 41 | 0.20 / 11.2 / 0.16 | 0.51 / 16.9 / 0.08 | 1.63 / 26.6 / 0.07 |
| (b) | 21 | 0.19 / 10.6 / 0.15 | 0.43 / 14.1 / 0.09 | 2.05 / 28.1 / 0.07 |

C is by far the least readable candidate. Pinned placement keeps the exemplar's slots for a different device set,
and the routes between them get long. Drawcheck and compactness therefore score C low, and that is why the learned
score picks C so rarely.

**(c) exemplar_copy (LLM-free), 90 pairs.**
- It delivers C on 41 pairs and the rules engine on 48. On 1 pair nothing was deliverable: the rules drawing of
  lt_Notch_and_band_suppress_filters fails the gate.
- DF-X_all 0.591 vs claude_pin 0.654: -0.062 [-0.107, -0.016], 29 W / 1 T / 60 L.
- The rules pairs score 0.508 against claude_pin 0.671.
- C is a candidate next to Claude's drafts, not a method on its own. The paper reports this arm, so C's share is
  never credited to Claude.

Reading:
1. **The lens's figure holds on the no-context drafts, and its conditions are now measured.**
   - The figure: +0.034 over 90, 0.640 -> 0.674 in v1, exactly as measured by the lens.
   - The gain is AnalogGenie -> AnalogGenie: +0.116 over 27 pairs. Amplifiers and amsnet / analogretriever
     queries copied from AnalogGenie exemplars lose.
   - Corrected (r7-llm review): it is fragile and in-sample. Wilcoxon p 0.064, sign p 0.64; nine pairs carry all of
     it (ar-2010 alone 23%); without the analoggenie -> analoggenie pairs it is -0.0004; exemplars whose ids are within
     5 of the query's give +0.120 (n=16), exemplars more than 100 ids away or from another source -0.002 (n=11): the
     gain is AnalogGenie sibling retrieval, not convention transfer in general. probe30 +0.012 (8 W / 13 L), the
     other 60 +0.046.
2. **On the method's own drafts (with context), C adds nothing yet.**
   - prefer_c -0.007, learned +0.006, both n.s. on probe30.
   - The candidate set's oracle gains +0.035, so the regret is a selection problem. The learned score does not
     pick C (3/21), and prefer_c takes C where Claude's context draft was better.
3. **C's readability is the cost**: bends 2.4x and crossings 8x those of Claude's draft. Any policy that delivers C
   delivers a less readable drawing.
4. **Not decided here, for the lead:**
   - the arms' default policy: prefer_c (the spec's rule) or learned;
   - whether C enters the method before the engine readability work lands (READABILITY_SPEC);
   - a type or source condition on the gate (e.g. no copy for amplifiers). Any such condition must be
     pre-registered and confirmed on val, since every number above is dev90 in-sample.

## 2026-11-18: R2 (mirror rule, B') and R4 (internal nets wired), offline at code 52857819 (R4: c2f4be96)

No model calls were made:
- `scripts/r7/mirror_offline.py` re-stages saved drafts in fresh Sessions and draws every B variant with the engine.
  The drafts are R1's replays (runs/r1/dev, read only): LLM-direct's 90 no-context drafts
  (`llm_draft-noprior-nobrief-noex`) and the probe30 pilot drafts with context (`llm_draft`).
- Re-staging is exact: the imported draft and the pre-R4 B have the run's sha on 90/90 and 30/30.
- At most 2 workers, `N2S_CPSAT_WORKERS=1`. Outputs are in `runs/r2/` (local, not committed). The tables come from
  `scripts/r7/analyze_r2.py`; the summary is `results/r7/r2_mirror_r4.json`.

Variants, all pinned from the same draft plan:
- **B** (claude_pin, as before R2 / R4);
- **B'** (B's plan with the gate sides of `arrangecheck.sym_report` on B's drawing);
- **B + R4** (internal nets wired);
- **B' + R4** (the pipeline now).

A missing or undeliverable candidate falls back as the pipeline would (B' -> B -> the draft A). B' was deliverable
whenever B was: 88/90 (B is not deliverable on i2n-2188 and lt_Notch_and_band_suppress_filters, as in R1).
All values are DF-X version 2 unless marked v1. CIs are paired bootstrap 95% (2000 resamples, seed 0); W/T/L means
wins / ties / losses at |d| > 1e-9.

**DF-X, B variants**

| comparison | LLM-direct drafts, n=90 | v1 | probe30 pilot drafts, n=30 |
|---|---|---|---|
| B' - B | +0.0067 [+0.0029, +0.0111] 23/59/8 | +0.0066 | +0.0073 [-0.0020, +0.0175] 8/16/6 |
| B + R4 - B | +0.0037 [+0.0017, +0.0062] 16/72/2 | +0.0037 | +0.0054 [+0.0017, +0.0103] 7/23/0 |
| B' + R4 - B | +0.0103 [+0.0054, +0.0160] 29/55/6 | +0.0102 | +0.0124 [+0.0009, +0.0254] 10/16/4 (Wilcoxon p 0.068, n.s.) |
| B' + R4 - B' | +0.0036 [+0.0016, +0.0059] 16/72/2 | +0.0036 | +0.0051 [+0.0017, +0.0095] 7/23/0 |
| B' + R4 - B + R4 | +0.0066 [+0.0028, +0.0109] 23/59/8 | +0.0064 | +0.0070 [-0.0022, +0.0171] 8/16/6 |
| B - A (draft) | +0.0102 [+0.0041, +0.0173] 37/37/16 | +0.0089 | +0.0151 [+0.0070, +0.0238] 16/13/1 |
| B' + R4 - A | +0.0205 [+0.0131, +0.0288] 49/30/11 | +0.0190 | +0.0276 [+0.0118, +0.0441] 19/9/2 |

Means on dev90: A 0.644, B 0.654, B' 0.661, B + R4 0.658, B' + R4 0.664. On probe30: A 0.665, B 0.680, B' + R4 0.693.
The spec expected +0.007 to +0.009 for B' and +0.004 for R4 (both v1, dev90); measured +0.0066 and +0.0037 (v1).

How much each changes (dev90; probe30 in brackets):
- B' changes 36 pairs [14]: 170 findings [93], 180 devices flipped [90], and 60 breaking pairs left as conflicts
  [41]. Conflicts are mostly rows of three or more devices on one bias line.
- R4 changes 21 pairs [8] and wires 89 internal nets [41].

**Per term** (dev90, B -> variant; W / L in brackets). Only orient_inv, pair_recall and label_f1 move; slots never
do.

| term | B' | B + R4 | B' + R4 |
|---|---|---|---|
| orient_inv | 0.739 -> 0.738 (15/11) | unchanged | 0.739 -> 0.738 (15/11) |
| pair_recall | 0.605 -> 0.714 (24/2) | unchanged | 0.605 -> 0.714 (24/2) |
| label_f1 | 0.771 -> 0.753 (2/9) | 0.771 -> 0.806 (16/2) | 0.771 -> 0.787 (14/8) |
| port_side | 0.769 -> 0.767 (0/1) | unchanged | 0.769 -> 0.767 (0/1) |

- B''s whole gain is pair_recall. orient_inv does not move.
- B' also costs label_f1: the engine routes differently once gate pins change side.
- R4's gain is label_f1 only.
- probe30 shows the same pattern: pair_recall +0.112, label_f1 -0.031 (B') / +0.057 (R4).

**Readability** (mean over the candidates' deliverable versions; complex in brackets)

| candidate | dev90 crossings | dev90 bends | probe30 crossings | probe30 bends |
|---|---|---|---|---|
| A (draft) | 0.31 (0.17) | 10.2 (15.3) | 0.30 (0.10) | 10.1 (14.4) |
| B | 0.80 (1.14) | 17.6 (24.7) | 0.57 (0.20) | 14.2 (20.0) |
| B' | 1.00 (1.62) | 18.4 (27.1) | 1.20 (2.00) | 16.0 (25.4) |
| B + R4 | 1.22 (2.31) | 21.8 (37.1) | 1.10 (1.80) | 19.6 (35.1) |
| B' + R4 | 1.55 (3.17) | 21.7 (37.0) | 1.77 (3.60) | 20.0 (37.0) |
| C (R4) | 1.78 (2.73) | 27.0 (43.1) | 2.14 (2.33) | 28.3 (42.2) |
| official (dev90) | 1.80 (3.27) | 11.2 (18.9) | | |

- Util does not change (0.083 for every B variant).
- The official drawings are counted with the same functions (drawcheck.crossing_points / bend_points on the
  resolved drawing).
- Wired internal nets add both crossings and bends, as the spec feared. Crossings stay below the official level
  on average only (complex B' + R4 3.17 against the official 3.27); bends are above the official level for every B
  variant (17.6-21.8 against 11.2) and nearly double it on complex pairs. Paired (added, r7-llm review): B -> B' + R4
  crossings +0.75 [+0.30, +1.30] 16/70/2, Wilcoxon p 0.0015; bends +4.1 [+1.7, +7.7], p 0.0005; R4 carries most of it
  (B -> B + R4: crossings +0.42, bends +4.2, both p <= 0.002; B -> B': +0.20, p 0.080, and +0.8, n.s.).

**By group** (B' + R4 - B, dev90):
- **Tier:**
  - complex +0.0242 [+0.0121, +0.0369] (21 W / 4 L);
  - medium +0.0066 [-0.0004, +0.0156];
  - simple +0.0001.
- **Type:**
  - power +0.0285 [+0.0097, +0.0495] (12/1, n=17);
  - reference_bias +0.0262 [+0.0097, +0.0454] (6/0, n=9);
  - oscillator +0.0123;
  - rf +0.0089;
  - amplifier +0.0053;
  - logic -0.0047 (0/1);
  - the rest 0 to +0.003.
- **Source:**
  - analoggenie +0.0150 [+0.0065, +0.0251] (n=42);
  - image2net +0.0166 [+0.004, +0.032] (n=17);
  - analogretriever +0.0006 (n=23);
  - amsnet, ltspice and circuitthink 0.
- **Largest single changes:** ag-2456 +0.134, i2n-1732 +0.089, i2n-1347 +0.083, ag-2460 +0.079, ag-2533 +0.078
  (four of the five are the label grids); worst ag-2580 -0.035, i2n-1927 -0.023, ag-1054 -0.021, ar-2393 -0.021.
- **probe30:** complex +0.034 [+0.007, +0.061], power +0.029; analogretriever -0.008 and amplifier -0.005 (ar-2393
  -0.065).

**The rule against the official drawing** (evaluation only). A finding is a pair of B the rule flips. Per pair, the
official drawing either faces it as the rule asks, faces it the other way, draws it with both gates on one side,
or does not draw it as one row pair.

| set | relation | n | as the rule asks | other facing | same side | not a row pair |
|---|---|---|---|---|---|---|
| dev90 flagged | all | 170 | 72 (53% of row pairs) | 30 | 34 | 31 (+3 no gate side) |
| | gate+channel | 66 | 38 (63%) | 13 | 9 | 6 |
| | gate only | 27 | 9 (38%) | 9 | 6 | 3 |
| | channel | 77 | 25 (48%) | 8 | 19 | 25 |
| dev90, every ruled pair | all | 424 | 251 (68%) | 45 | 72 | 56 |
| | gate+channel | 162 | 107 (71%) | 17 | 27 | 11 |
| | gate only | 67 | 36 (58%) | 14 | 12 | 5 |
| | cross_coupled | 13 | 11 (85%) | 2 | 0 | 0 |
| | channel | 182 | 97 (68%) | 12 | 33 | 40 |
| probe30 flagged | all | 93 | 40 (52%) | 17 | 20 | 16 |
| | gate+channel | 36 | 25 (78%) | 4 | 3 | 4 |
| | gate only | 15 | 4 (27%) | 8 | 3 | 0 |
| | channel | 42 | 11 (37%) | 5 | 14 | 12 |

- **How often the rule is wrong.** On the flipped pairs the official disagrees with the rule's facing in 64 of the
  136 it draws as one row pair (47%; probe30 37 / 77, 48%). That is worse than the spec's 30%.
- **What DF-X rewards instead.** DF-X's pair_recall rewards any mirroring, and the official draws 102 of the 170
  flagged pairs mirrored (60%, either facing). That is where B''s gain comes from, and why orient_inv stays flat.
  Of those 102, 72 (71%) face as the rule asks; the facing-aware column added by the r7-llm review (pair_facing, the
  official's neighbour mirror pairs drawn with the official's facing) moves +0.103 [+0.054, +0.156] (p 0.0003) next
  to pair_mirror_nbr's +0.125, so most of B''s mirroring comes with the official's facing; gate-only pairs do not
  (9 of 18).
- **Where Claude departs.** Over every ruled pair, the official agrees with the rule in 68% of its row pairs (the
  dev-wide rates: inward 72% gate+channel, outward 72% shared channel). Claude's departures from the rule sit where
  the official is mixed.
- **The weakest relation is gate only.** Its facing is right in 9/24 flipped row pairs, though the official
  mirrors 18 of the 27.
- **How the flagged pairs were drawn:** 140 same side, 29 outward where the rule wants inward, 1 inward.

**Selection** (the reference-free selection score, ties to the earlier version; vs the R1 choice over A, B)

| policy | dev90 | picks (dev90) | probe30 |
|---|---|---|---|
| A, B (as R1) | 0.6492 | A 72, B 18 | 0.6675 |
| B' replaces B | +0.0014 [+0.0000, +0.0030] | A 72, B' 18 | -0.0003 [-0.0075, +0.0084] |
| B' extra candidate | +0.0007 [-0.0000, +0.0018] | A 70, B 17, B' 3 | +0.0007 [-0.0065, +0.0090] |
| R4, no B' | +0.0019 [+0.0003, +0.0039] | A 71, B 19 | -0.0001 [-0.0030, +0.0027] |
| R4, B' replaces B (now) | +0.0039 [+0.0011, +0.0071] | A 71, B' 19 | +0.0045 [-0.0042, +0.0157] |
| R4, B' extra candidate | +0.0044 [+0.0015, +0.0078] | A 68, B 18, B' 4 | +0.0045 [-0.0042, +0.0157] |

- **Through selection, B' and R4 reach llm_draft only weakly.** The learned score picks the draft A in about 70 of
  90 pairs, so llm_draft gains +0.004 where draft_plan_only gains +0.010.
- **Replace and extra candidate select alike.** Offered both, the score mostly keeps the unmirrored, more readable
  B. The pipeline uses replace (`drivers.MIRROR_POLICY`).
- **With candidate C** (prefer_c, the C arms' policy):
  - dev90 0.6854 -> 0.6871, +0.0017 [+0.0001, +0.0034];
  - probe30 unchanged (C takes the pairs where B' matters).
- **C under R4:** the same file as R1's on 39 of 41 gated pairs; ag-2560 -0.020 and ag-2580 -0.013 (their
  exemplars label internal nets).
- **oracle_pin under R4:** the official drawings label internal nets in 2 of the 90 pairs (ag-2560 n1 / n3,
  ag-2580 n3). oracle_pin changes on those 2 at most; it was not re-run.

Reading:
1. **B' + R4 is the confirmed LLM-free part of R2 and R4.** It adds +0.010 to claude_pin over 90 pairs, at the
   spec's expected size. The gain sits in complex power and reference circuits (AnalogGenie and image2net).
2. **Both gains are partly the metric.**
   - B''s gain is pair_recall only: mirroring, whatever the facing.
   - R4's gain is label_f1 only.
   - The rule's facing is right in about half the flipped pairs.
3. **Readability is the cost.**
   - Crossings: 0.80 -> 1.55, complex 1.14 -> 3.17.
   - Bends: 17.6 -> 21.7, complex 24.7 -> 37.0.
   - The four label grids become mostly wired drawings. Nets drawn as labels (B -> B' + R4): ag-2456 25 -> 10 of
     30, ag-2460 25 -> 9 of 30, ag-2533 15 -> 8 of 20, i2n-1347 24 -> 3 of 24. DF-X gains +0.134, +0.079, +0.078
     and +0.083 on them.
   - Whether the wired grids are more acceptable to a reader needs a look at the drawings (not done here).
4. **Integration check.**
   - The probe30 pilot drafts were replayed through `run_draft` at 52857819 (`runs/r2/run_int.sh`: run_studio
     `--arm llm_draft --cache-mode read`, clean tree; 36 calls, all from the read-only cache, 0 misses).
   - On 30/30 pairs the delivered B is the same file as the offline B' + R4, and the unmirrored B is the same file
     as the offline B + R4.
   - B' replaced B on the same 14 pairs; A and C are the same files.
5. **Clock gates.** Pairs sharing a clock gate (two clocked switches) were flagged 10 times on dev90, and the
   official faced none of them as the rule asks. Bias-gate pairs: gate+channel right in 38 of 58 row pairs, gate
   only 9 of 23. Excluding clock gates was not done: it would be tuning on these pairs.
6. **Not decided here, for the lead:**
   - whether to keep the gate-only relation in the mechanical rule;
   - whether to exclude shared clock gates from the rule (confirm on val first);
   - whether H3.7 splits the shared-gate rate (gate+channel 72% / gate only 56%);
   - whether R4's bend cost is acceptable before the readability branch's routing work lands.

## 2026-11-18: R3, arrangement findings for look -> fix, the draft repair and selection, offline at code 0554521e

No model calls. scripts/r7/analyze_r3.py reads saved drawings only: LLM-direct's 90 dev_confirm90 drafts (the scored
version of runs/r7/dev/llm_direct, read only), their official drawings, R2's re-staged probe30 pilot candidate sets
(runs/r2/pilot: A, B' + R4, C) and LLM-direct's dev90 candidate sets (runs/r2/noctx), and the pilot's own loop runs
(runs/r7/dev/llm_draft_loop, read only). prior_conflict uses the hold-out prior (models/r7/layout_prior_devholdout.pkl);
the noctx selection runs without a prior, as the -noprior replay arm. Results: results/r7/r3_arrangement.json. CIs
are paired bootstrap 95% (2000 resamples, seed 0); W/L at |d| > 1e-9. DF-X version 2.

**(1) Findings per pair** (LLM-direct's drafts, dev90; the official drawings of the same pairs beside them)

| finding | drafts: findings | drafts: pairs flagged | official: findings | official: pairs flagged |
|---|---|---|---|---|
| label_only_device (any device) | 5 pairs, 154 devices | 5 | 0 | 0 |
| label_only_device must-fix (> 0.5) | 4 | 4 (ag-2456, ag-2460, ag-2533, i2n-1347; share 1.0) | 0 | 0 |
| mirror_same_side | 170 (40.5% of ruled pairs) | 36 | 58 (14.6% of ruled pairs) | 25 |
| prior_conflict (p >= 0.85) | 605 (9.6% of confident relations) | 57 | 429 (6.8%) | 47 |
| strip | 17 | 17 | 12 | 12 |

- **By tier** (drafts, findings per pair; official in brackets): mirror simple 0.2 (0.27), medium 0.9 (0.4),
  complex 4.6 (1.3); prior_conflict simple 1.1 (0.4), medium 3.9 (2.7), complex 15.2 (11.3); strip 0.20 (0.17),
  0.13 (0.13), 0.23 (0.10); the four must-fix drafts are complex power.
- **By source** (drafts / official, findings per pair): analoggenie mirror 3.5 / 1.0, prior 12.5 / 8.8, strip 0.29 /
  0.17 (n=42); analogretriever mirror 0.17 / 0.26, prior 0.78 / 0.70 (n=23); image2net mirror 0.71 / 0.41, prior 3.5
  / 2.6 (n=17).
- **Pilot candidates** (probe30, as the pipeline draws them now): A 93 mirror findings (14 pairs), 259 prior
  conflicts (20 pairs), 11 strips, 1 must-fix (ag-2456: the context draft is still a label grid; the context drafts of
  ag-2460 and i2n-1347 are not); B' 0 mirror findings (by construction), the same 259 prior conflicts as A (B keeps
  A's positions), 10 strips; C (21 pairs) 29 mirror findings, 312 prior conflicts.
- **Label-only devices below the must-fix are mostly the engine's**: on the pilot, 8 of 30 drafts A have any, against
  13 of 30 B' (shares up to 0.36) and 11 of 21 C; the official mean is 0.2%.

**(2) How often each finding fires on the official drawings** (the false-positive rate of the checker; the dev90
official drawings belong to the hold-out families, so they are outside every table it uses)
- label_only_device: 0 of 90 official drawings have a single label-only device; the must-fix fires on 0 of 90, and on
  1 of 2391 dev official drawings dev-wide (ar-321, share 0.57).
- mirror_same_side: 25 of 90 official drawings (28%) are flagged, with 58 findings: 14.6% of the official ruled
  pairs are flagged as fixable findings, against 40.5% of Claude's. Corrected (r7-llm review): with the conflicts
  (breaking pairs that cannot be flipped) the rule breaks 27.6% of the official ruled pairs (58 + 52 of 398) and
  54.5% of Claude's (170 + 59 of 420).
- prior_conflict: 47 of 90 (52%), 429 findings: the official drawings break 6.8% of the prior's confident relations,
  Claude's drafts 9.6%. A conflict is a weak signal: the two rates are close.
- strip: 12 of 90 (13%; the p90 table predicts 10%). Of the 17 drafts flagged, the official drawing of the same pair
  is itself above the p90 in 6 (median official aspect of those pairs 2.33).

**Each finding against the official drawing** (evaluation only)
- mirror_same_side (drafts, 170): the official faces the pair as the rule asks in 72, the other way in 30, same side
  in 34, not as a row pair in 31 (as R2: right in 53% of the official row pairs). Pilot A: 40 / 17 / 20 / 15.
- prior_conflict (drafts, 605): the official takes the prior's relation in 425 (70%), the draft's in 142 (23%),
  neither in 38. By axis: y 321 / 420 (76%), x 104 / 185 (56%, mirror-free). Complex 312 / 455 (69%), medium 87 / 118,
  simple 26 / 32. Pilot A (context drafts): 205 / 259 (79%; y 120 / 151, x 85 / 108). Following every conflict would
  move 70-79% of these relations to the official's and 15-23% away from it.
- strip: see (2).

**(3) DF-X if every mirror finding were applied** (the flipped devices mirrored about their own centre, positions
unchanged; label_f1 and port_side kept, as the lens's orientation counterfactual)

| candidates | n | gain | W / L | tiers |
|---|---|---|---|---|
| LLM-direct drafts A (dev90) | 90 | +0.0082 [+0.0046, +0.0126] | 25 / 5 | simple +0.0001, medium +0.0061, complex +0.0185 [+0.0091, +0.0292] |
| pilot drafts A (probe30) | 30 | +0.0086 [-0.0002, +0.0182] | 9 / 4 | medium -0.0009, complex +0.0267 |
| C (pilot, 21) | 21 | -0.0036 [-0.0128, +0.0044] | 4 / 6 | |
| C (dev90, 41) | 41 | -0.0012 [-0.0064, +0.0038] | 8 / 8 | |
| B -> B' (R2's post-pass, re-read) | 88 / 30 | +0.0067 [+0.0027, +0.0112] / +0.0070 [-0.0022, +0.0171] | 23 / 8, 8 / 6 | |

- On A the gain is pair_recall (+0.099); orient_inv moves +0.0008, as for B' in R2: DF-X rewards the mirroring,
  whatever the facing.
- By source (A, dev90): analoggenie +0.013 [+0.006, +0.021] (n=42), image2net +0.011 (n=17), analogretriever +0.0006
  (n=23), the rest 0. By type: power +0.025 [+0.010, +0.041] (n=17), reference_bias +0.016 (n=9), logic +0.008,
  oscillator +0.008, the rest within +-0.0035.
- On C the mirror findings are bad advice (orient_inv -0.015): C copies an official exemplar's facing, which the rule
  would overturn. The look -> fix still shows them (C is a version like any other); a decision for the lead below.
- This is a ceiling for A: the gain reaches the delivered drawing only if Claude flips the flagged devices, which
  only a live run shows.

**(4) Selection: the calibration of W_ARRANGEMENT** (every candidate re-scored by drivers.score_version with the R3
parts; the weight w of the soft term over a grid; label_only fixed at -4; against the pre-R3 score)

| w | pilot A / B | pilot A / B / C | dev90 A / B (check) | dev90 A / B / C (check) |
|---|---|---|---|---|
| 0, label_only off (before R3) | 0.6721 | 0.6784 | 0.6531 | 0.6518 |
| 0, label_only on | +0.0000 | +0.0000 | +0.0025 [+0.0000, +0.0065] 2 / 0 | +0.0015 1 / 0 |
| 1 | +0.0048 [+0.0000, +0.0123] 2 / 0 | -0.0028 1 / 1 | +0.0031 5 / 3 | +0.0020 4 / 3 |
| 2 | +0.0064 3 / 0 | -0.0012 2 / 1 | +0.0034 7 / 4 | +0.0031 7 / 6 |
| **4 (chosen)** | **+0.0098 [+0.0021, +0.0195] 5 / 0** | **+0.0023 [-0.0112, +0.0142] 5 / 2** | **+0.0057 [+0.0021, +0.0101] 16 / 4** | **+0.0064 [+0.0014, +0.0123] 14 / 7** |
| 8 | +0.0144 [+0.0048, +0.0265] 8 / 0 | -0.0019 5 / 4 | +0.0069 20 / 4 | +0.0061 16 / 7 |
| 16 | +0.0173 10 / 0 | +0.0015 7 / 4 | +0.0067 22 / 4 | +0.0070 19 / 7 |
| 32 | +0.0178 11 / 0 | +0.0015 7 / 4 | +0.0062 24 / 5 | +0.0078 22 / 6 |

- Picks at w = 4: pilot A / B: A 16, B 14 (before: A 21, B 9); dev90 A / B: A 52, B 38 (before 71 / 19; 23 picks
  change: 21 A -> B', 2 B' -> A). Regret
  (o2 - selected): pilot A / B 0.0245 -> 0.0147, dev90 A / B 0.0141 -> 0.0084.
- **Chosen w = 4**: no policy loses on average on either set. At 8 the pilot A / B / C choice loses; larger weights
  let the term (up to 3 w) outweigh drawcheck errors (10 each) and hand most picks to B'.
- **Corrected (r7-llm review): the check is not independent of the calibration.** The dev90 check contains the 30
  probe pairs whose official drawings the weight was calibrated against. On the 60 other pairs, A / B is +0.0020
  [-0.0008, +0.0055] 8/49/3 (Wilcoxon p 0.32: not significant) and A / B / C +0.0069 [+0.0012, +0.0140] 10/47/3
  (p 0.068); the dev90 figure's significance comes from the 30 calibration pairs (+0.0130), of which the label-only
  term alone is +0.0076 (ag-2460, i2n-1347). The pilot's +0.0098 is in-sample with exact sign and Wilcoxon p 0.0625
  (5 W / 0 L), and a leave-one-out choice on the pilot picks 32 (16 once), not 4. w = 4 stays as a dev-tuned default
  and is confirmed on val (EXPERIMENT_PROTOCOL). Details: the "r7-llm review fixes" entry.
- **Which part carries it** (each part alone at w = 4, over the score with the label-only term):

  | part | pilot A / B | pilot A / B / C | dev90 A / B | dev90 A / B / C |
  |---|---|---|---|---|
  | all three | +0.0098 5 / 0 | +0.0023 5 / 2 | +0.0031 [+0.0007, +0.0060] 14 / 4 | +0.0050 13 / 7 |
  | mirror share | +0.0078 [+0.0005, +0.0172] 4 / 0 | +0.0050 3 / 0 | +0.0022 [+0.0004, +0.0046] 10 / 3 | +0.0021 9 / 4 |
  | prior-conflict share | 0 | 0 | 0 (no prior) | 0 (no prior) |
  | strip | +0.0020 1 / 0 | -0.0027 2 / 2 | -0.0003 4 / 2 | +0.0031 6 / 3 |

  The prior share never changes a pick: B keeps A's positions, so A and B carry the same conflicts, and on the pilot
  it does not move C either. The strip is noise (-0.003 to +0.003). The gain is the mirror share moving the pick to
  B' where A has mirror findings: R2's pair_recall gain reaching llm_draft, which the learned score had blocked
  (it picked A in about 70 of 90 pairs).
- **The label-only term** changes 2 of 90 dev90 picks (two grid drafts lose to their wired B: +0.0025) and none on
  the pilot (its one grid, ag-2456, was already not picked).
- **Readability of the picks** (mean crossings / bends): pilot A / B 0.77 / 12.5 -> 0.93 / 13.8; pilot A / B / C
  0.87 / 13.7 -> 1.33 / 17.9; dev90 A / B 0.50 / 12.6 -> 1.08 / 17.1 (0.77 / 14.6 from the label-only term alone:
  the grids become wired B); dev90 A / B / C 0.62 / 13.8 -> 1.03 / 17.8. Official dev90: 1.80 / 11.2. Crossings stay
  below the official level, bends rise above it.
- **The pilot's own loop runs** (every version, pre-R2 B): the final selection changes on 1 of 30 pairs at w >= 1
  (+0.002); regret 0.0161 -> 0.0142.
- **Integration check**: the probe30 pilot drafts replayed through run_draft at 0554521e (run_studio --cache-mode
  read, read-only cache copy, 2 workers; runs/r3int, runs/r3/run_int.sh) deliver llm_draft at 0.6819, exactly the
  offline w = 4 number (R2's replay 0.6721; +0.0098, 5 W / 0 L; the 5 changed picks ag-1077, ag-1446, ag-2460,
  amsnet-642, i2n-1732 are A -> B'). ag-2456's draft is label-only: its new repair request is a cache miss (recorded
  as an infrastructure failure, no model call), so A stays the grid draft and B' is picked.

**The look -> fix loop before R3 (mechanism baseline for the live run)**: on the 30 pilot loop bases the checker
finds 93 mirror findings, 258 prior conflicts, 11 strips and 9 label-only devices. The loop, which was shown none of
them, resolved 4 mirror findings, 9 prior conflicts and 1 label-only device, and created 2 mirror findings and 17
prior conflicts (its 48 operations: place 19, move 12, move_label 6, wire_net 6, align 3, flip 1, tcl 1; 37 applied,
7 refused, 4 failed). The live measure of R3 is the share of shown findings resolved per kind, against these rates.

**The matched control**: the pilot loop applied 37 of the 48 operations it asked for. draft_random_fix used to
draw plan operations only; 24 of the 30 pilot loops worked on the draft A, where plan operations are refused, so the
control would have applied none there. It now draws operations that can act on its base and stops at the loop's
applied count (n_look_ops_applied).

Reading:
1. **The must-fix is clean.** It fires on the 4 known grids and on 0 of 90 official drawings (1 of 2391 dev-wide). It
   costs one repair call on those pairs in both drafting arms; without a usable repair, the selection score sends the
   pick to the wired B (dev90 +0.0025, 2 pairs).
2. **Mirror findings carry the measurable value**: +0.008 DF-X on A if all applied (complex +0.019), and through
   the selection term +0.006 to +0.010 on llm_draft without any model call. Both are mostly pair_recall: DF-X rewards
   mirroring whatever the facing, and the rule's facing is right in about half the flagged pairs. Corrected (r7-llm
   review): the selection gain is in-sample; out of calibration (60 pairs) A / B is +0.0020, not significant.
3. **Prior conflicts are numerous and only moderately right.** Claude's drafts break 9.6% of the confident relations,
   official drawings 6.8%; the prior is right in 70% (pilot 79%) of the conflicts. On complex circuits a draft gets
   about 15 of them, so the request shows at most 6 per kind, highest p first.
4. **Strip is weak**: 13% of official drawings are flagged, and 6 of 17 flagged drafts have an official drawing that
   is just as wide. Its selection effect is noise (-0.003 to +0.003).
5. **Cost**: selection now picks B' more often, which is less readable (crossings and bends up, see above). Whether
   Claude acts on the findings, and what that costs in calls, needs the live run (llm_draft_loop vs draft_random_fix,
   probe30 first).

## 2026-11-18: R5 part 1, the live knob ablations of the draft re-scored under DF-X version 2 (offline)

Setting (the lead's live runs, read only): dev_probe30, code b0577d19 (main checkout), one live draft per pair and
arm; draft_only replays the pilot's draft (llm_draft_loop's draft A); the knob arms are fresh draws with one context
section removed. Records <main>/runs/r7/dev/draft_only*.jsonl and llm_direct.jsonl, re-scored by
scripts/r7/rescore_dfx.py into runs/r5_dfx2 (gitignored; version 1 reproduced on 30/30 per arm, 90/90 for
llm_direct; no errors). Tables: results/r7/r5_knobs_dfx2.md and r5_knobs_dfx1.md (analyze7 --common, 30 pairs),
per-group CIs results/r7/r5_knobs.json (scripts/r7/analyze_r5.py --knobs-only; paired bootstrap 95%, 2000
resamples, seed 0, analyze7.boot_ci; W/T/L at |d| > 1e-9). No model calls.

**Completeness.** All five knob arms have 30 / 30 pairs, no infrastructure errors. The lead's table had 29 common
pairs: draft_only-nobrief's i2n-1733 (+0.119) was added at 07:59; draft_only-norules finished at 08:24 (30 pairs).

**Overall, against draft_only** (mean base -> arm, difference, CI, W/T/L, Wilcoxon p)

| removed | DF-X | means | difference | W/T/L | p |
|---|---|---|---|---|---|
| -noprior | v2 | 0.665 -> 0.662 | -0.0034 [-0.0308, +0.0260] | 11/5/14 | 0.653 |
| | v1 | 0.647 -> 0.644 | -0.0028 [-0.0301, +0.0259] | 11/5/14 | 0.692 |
| -noex | v2 | 0.665 -> 0.634 | -0.0318 [-0.0764, +0.0060] | 10/3/17 | 0.178 |
| | v1 | 0.647 -> 0.615 | -0.0313 [-0.0706, +0.0033] | 10/2/18 | 0.131 |
| -nobrief | v2 | 0.665 -> 0.699 | **+0.0337 [+0.0052, +0.0621]** | 19/5/6 | 0.010 |
| | v1 | 0.647 -> 0.681 | +0.0340 [+0.0057, +0.0622] | 19/5/6 | 0.009 |
| -norules | v2 | 0.665 -> 0.629 | **-0.0366 [-0.0656, -0.0076]** | 8/4/18 | 0.019 |
| | v1 | 0.647 -> 0.613 | -0.0333 [-0.0636, -0.0039] | 9/2/19 | 0.034 |
| llm_direct (no context) | v2 | 0.665 -> 0.644 | -0.0212 [-0.0569, +0.0134] | 13/3/14 | 0.455 |
| | v1 | 0.647 -> 0.628 | -0.0189 [-0.0526, +0.0142] | 13/3/14 | 0.455 |

DF-X v2 shifts every arm up by about the same amount (+0.015 to +0.019: the empty-reference label sets of 5-6 pairs);
no paired conclusion changes between versions. On the lead's 29 pairs (v1) -noex was -0.036 [-0.078, -0.002]; with
i2n-1733 it is -0.031 [-0.071, +0.003] (v1) / -0.032 [-0.076, +0.006] (v2): the exemplars still help on average, but
the CI now touches 0.

**By tier** (v2; v1 within 0.004 everywhere)

| removed | simple (n=10) | medium (n=10) | complex (n=10) |
|---|---|---|---|
| -noprior | +0.019 [-0.021, +0.073] 2/5/3 | -0.028 [-0.079, +0.022] 4/0/6 | -0.001 [-0.045, +0.040] 5/0/5 |
| -noex | -0.060 [-0.174, +0.026] 2/3/5 | -0.041 [-0.085, +0.006] 3/0/7 | +0.005 [-0.031, +0.039] 5/0/5 |
| -nobrief | **+0.066 [+0.015, +0.128]** 5/4/1 | **+0.039 [+0.007, +0.069]** 8/1/1 | -0.003 [-0.051, +0.037] 6/0/4 |
| -norules | +0.003 [-0.033, +0.043] 2/4/4 | **-0.066 [-0.109, -0.022]** 3/0/7 | -0.047 [-0.098, +0.003] 3/0/7 |
| llm_direct | -0.002 [-0.037, +0.037] 3/3/4 | -0.050 [-0.124, +0.022] 4/0/6 | -0.012 [-0.070, +0.040] 6/0/4 |

**By source** (v2): -nobrief analoggenie +0.028 [-0.017, +0.079] 11/0/4 (n=15), analogretriever +0.032 [-0.009,
+0.078] 3/4/1 (n=8), image2net +0.048 (n=3), amsnet +0.091 (n=2); -norules analoggenie -0.045 [-0.078, -0.012]
4/0/11; -noex analogretriever -0.090 [-0.234, +0.023] 2/2/4, analoggenie -0.016 (n=15).
**By type** (v2, n >= 4): -nobrief amplifier +0.042 [-0.002, +0.085] 4/2/1 (n=7), power +0.005 [-0.035, +0.043]
7/0/5 (n=12), reference_bias +0.043 [+0.035, +0.056] 4/0/0 (n=4); -norules power -0.044 [-0.089, -0.003], reference_bias
-0.078 [-0.090, -0.060] 0/0/4; -noex reference_bias -0.071 [-0.105, -0.025] 0/0/4, power +0.007.

**Terms** (v2 means, draft_only -> arm):

| removed | row_ari | col_ari | tau_y | orient_inv | pair_recall | port_side | label_f1 | crossings | bends |
|---|---|---|---|---|---|---|---|---|---|
| (draft_only) | 0.479 | 0.592 | 0.730 | 0.760 | 0.523 | 0.769 | 0.699 | 0.30 | 10.1 |
| -noprior | 0.503 | 0.603 | 0.731 | 0.762 | 0.481 | 0.753 | 0.687 | 0.27 | 9.8 |
| -noex | 0.478 | 0.538 | 0.677 | 0.737 | 0.465 | 0.766 | 0.713 | 0.17 | 12.8 |
| -nobrief | 0.570 | 0.621 | 0.735 | 0.790 | 0.597 | 0.763 | 0.752 | 0.30 | 13.1 |
| -norules | 0.547 | 0.563 | 0.706 | 0.770 | 0.333 | 0.705 | 0.583 | 0.00 | 6.3 |
| llm_direct | 0.528 | 0.566 | 0.725 | 0.743 | 0.446 | 0.696 | 0.700 | 0.37 | 10.3 |

Reading:
1. **The brief hurts, on simple and medium circuits only**: +0.066 and +0.039 without it, complex -0.003. Its loss
   is rows (row_ari +0.091 without it), pair_recall (+0.074) and labels (+0.053), at a readability cost without it
   (bends 10.1 -> 13.1).
2. **The house rules help** (-norules -0.037, 8/4/18; medium -0.066, complex -0.047): without them pair_recall falls
   0.523 -> 0.333 and label_f1 0.699 -> 0.583, while the drawings get simpler (0 crossings, 6.3 bends).
3. **The exemplars help on simple and medium** (tau_y, col_ari, pair_recall), complex flat; the prior hints change
   nothing measurable (-0.003, 11/5/14).
4. One draft per pair and arm: the -noprior difference (a re-draw with nearly the same context) has the CI
   [-0.031, +0.026], an upper bound for the run-to-run noise of a single comparison. Only -nobrief and -norules clear
   it.

## 2026-11-18: R5 part 2, why the brief hurt (offline diagnosis on the knob drafts; dev-wide claim precision)

No model calls. Inputs: the saved draft requests and scored drawings of the knob arms (<main>/runs/r7/dev, read
only), their v2 records (runs/r5_dfx2), the probe30 official drawings, and every dev official drawing outside the
hold-out families (learn_conventions, 2392 drawings). Code: n2s.studio.briefclaims (each statement of the brief that
implies something about the drawing, with a reference-free test), learn_conventions (rates brief_<kind>_<test>
[@qualifier]; learned_conventions.json regenerated with --no-index: 89 new keys, every old key identical),
scripts/r7/analyze_r5.py -> results/r7/r5_brief.json. The version-1 brief is rebuilt by the current code exactly as
the runs sent it (30 / 30 pairs byte-equal to the saved request section; brief.py is unchanged since b0577d19).

**Request lengths at b0577d19** (draft_only, characters of the user message; means per tier)

| tier | n devices (median) | request | brief section | brief share | hints | exemplars | house rules |
|---|---|---|---|---|---|---|---|
| simple | 6 | 18,047 | 1,857 | 10.1% | 2,075 | 1,126 | 7,996 |
| medium | 17.5 | 29,067 | 4,001 | 13.5% | 7,523 | 1,813 | 7,996 |
| complex | 36.5 | 38,191 | 6,143 | 16.0% | 8,715 | 3,075 | 7,996 |

Brief parts (characters, simple / medium / complex): header 294 / 302 / 310, ports-rails-pairs-cells 235 / 289 /
412, device list 348 / 1,190 / 1,494, high fan-out 10 / 49 / 98, structures 164 / 1,024 / 2,475, signal and feedback
211 / 222 / 278, branches 79 / 246 / 106, stack levels 82 / 143 / 229, hypotheses 270 / 371 / 576.

**Each statement on the drafts** (share of claim instances followed; counted claims per device pair / path step;
probe30; official = the official drawings of the same pairs)

| statement | official | draft_only | -noprior | -noex | -nobrief | -norules | llm_direct |
|---|---|---|---|---|---|---|---|
| stack levels as rows | 0.41 | 0.70 | 0.67 | 0.63 | **0.56** | 0.57 | **0.56** |
| stack levels in order | 0.73 | 0.88 | 0.85 | 0.84 | 0.81 | 0.84 | 0.80 |
| branch as a column (per step) | 0.51 | 0.54 | 0.57 | 0.55 | 0.57 | 0.61 | 0.56 |
| rail-like net drawn as a rail (7 nets) | 0.29 | 1.00 | 1.00 | 0.86 | 0.71 | 1.00 | 0.71 |
| high fan-out net labelled | 0.39 | 0.62 | 0.59 | 0.55 | 0.58 | 0.88 | 0.62 |
| "bias line" labelled | 0.00 | 0.29 | 0.43 | 0.29 | 0.29 | 0.71 | 0.43 |
| port-direction side | 0.47 | 0.32 | 0.29 | 0.29 | 0.26 | 0.68 | 0.24 |
| signal path left to right (per step) | 0.84 | 0.84 | 0.84 | 0.85 | 0.79 | 0.81 | 0.82 |
| feedback outside the path | 0.50 | 0.35 | 0.50 | 0.30 | 0.40 | 0.45 | 0.40 |
| diff pair level and mirrored | 0.71 | 0.68 | 0.64 | 0.64 | 0.61 | 0.39 | 0.50 |
| tail centred | 0.55 | 0.37 | 0.39 | 0.45 | 0.39 | 0.50 | 0.34 |
| mirror in one row | 0.88 | 0.82 | 0.85 | 0.82 | 0.85 | 0.97 | 0.79 |
| mirror reference at an end | 0.79 | 0.97 | 0.94 | 0.91 | 0.94 | 0.94 | 0.94 |
| mirror load in one row | 1.00 | 0.86 | 0.91 | 0.91 | 0.95 | 0.91 | 1.00 |
| cascode in one column | 0.57 | 0.64 | 0.67 | 0.62 | 0.64 | 0.72 | 0.61 |
| bias leg outside its users | 0.69 | 0.84 | 0.84 | 0.81 | 0.81 | 0.81 | 0.84 |

The level-row pull is the one statement that separates the arms with the brief (0.63-0.70) from those without it
(0.56), against an official 0.41 (dev-wide 0.36); with the brief but without the house rules it is absent (0.57).
Per pair, the brief draft's excess over the nobrief draft correlates with the row_ari difference (Spearman 0.47,
p 0.012, n=28) but not with the DF-X difference (0.08, p 0.69).

**The 19 + 6 pairs** (nobrief - brief DF-X v2; a statement listed as official / brief draft / nobrief draft, the
share of its instances followed, margin 0.05; the lead's 18 + 6 on 29 pairs plus i2n-1733)

| pair | nobrief - brief | brief draft followed it, official does not (implicated) | brief draft followed it, official too | nobrief draft followed it, official too |
|---|---|---|---|---|
| ag-972 | +0.288 | levels 0.00/1.00/0.00; levels_order 0.85/1.00/0.85 | - | - |
| ar-2052 | +0.143 | - | - | - |
| ag-2580 | +0.124 | - | mirror_load[high] XM19 1.00/1.00/0.00; branch 0.50/0.50/0.00 | branch 1.00/0.50/1.00; high_fanout n3 1.00/0.00/1.00 |
| ar-6206 | +0.120 | levels 0.00/0.43/0.29 | - | branch 1.00/0.00/1.00; levels_order 0.62/0.38/0.50 |
| i2n-1733 | +0.119 | levels 0.46/0.64/0.46; levels_order 0.85/0.91/0.85 | port_dir[out] Vc 1.00/1.00/0.00 | - |
| amsnet-642 | +0.110 | signal_path[names] 0.50/1.00/0.50; levels 0.46/0.64/0.46 | - | - |
| amsnet-607 | +0.073 | - | - | - |
| ag-1474 | +0.062 | high_fanout X 0.00/1.00/0.00 | levels 0.83/0.58/0.42; high_fanout VZ 1.00/1.00/0.00 | branch 1.00/0.50/1.00; branch 0.50/0.00/0.50; branch 0.60/0.40/0.60 |
| ar-510 | +0.055 | - | - | - |
| ag-1077 | +0.041 | - | - | - |
| ag-1758 | +0.041 | - | levels_order 0.93/0.93/0.80 | high_fanout Z 1.00/0.00/1.00 |
| i2n-1732 | +0.038 | levels 0.37/0.45/0.37 | - | - |
| ag-1546 | +0.033 | mirror_ref_end[medium|several] XM11 0.00/1.00/0.00; bias_branch[medium] XM11 0.00/1.00/0.00; levels 0.54/0.79/0.67; high_fanout n1 0.00/1.00/0.00; high_fanout VB2 0.00/1.00/0.00; bias_line n1 0.00/1.00/0.00 | - | - |
| ag-2533 | +0.032 | high_fanout n3 0.00/1.00/0.00; bias_line n3 0.00/1.00/0.00 | tail_centred[high] XM11 1.00/1.00/0.00; tail_centred[high] XMD2 1.00/1.00/0.00 | - |
| ag-2484 | +0.017 | levels_order 0.65/0.95/0.89 | - | tail_centred[high] XM11 1.00/0.00/1.00; tail_centred[high] XMD2 1.00/0.00/1.00 |
| ag-2456 | +0.009 | levels 0.35/0.89/0.46; levels_order 0.64/0.97/0.78; high_fanout VOUT 0.00/1.00/0.00 | high_fanout VG2 1.00/1.00/0.00; high_fanout VC 1.00/1.00/0.00 | diff_pair[medium] XM12,XM13 1.00/0.00/1.00; diff_pair[medium] XMD4,XMD3 1.00/0.00/1.00; tail_centred[high] XM11 1.00/0.00/1.00 |
| ct-013 | +0.006 | - | - | - |
| ag-1211 | +0.006 | diff_pair[medium] XM17,XM19 0.00/1.00/0.00; tail_centred[medium] XM5 0.00/1.00/0.00; branch 0.00/0.50/0.00; levels 0.44/0.49/0.40; rail_like VIN 0.00/1.00/0.00; high_fanout VP 0.00/1.00/0.00; port_dir[in] VCONT5 0.00/1.00/0.00 | branch 0.50/0.50/0.00; port_dir[in] VCONT2 1.00/1.00/0.00; port_dir[in] VCONT4 1.00/1.00/0.00 | cascode[medium|shared] XM7,XM9 1.00/0.00/1.00; cascode[medium|shared] XM6,XM8 1.00/0.00/1.00; branch 0.67/0.33/0.67 |
| ag-1324 | +0.002 | levels 0.19/0.55/0.19; rail_like VIN 0.00/1.00/0.00; high_fanout VP 0.00/1.00/0.00 | mirror[high|several] XMP11 1.00/1.00/0.00; levels_order 0.68/0.72/0.61; high_fanout VB3 1.00/1.00/0.00 | mirror_load[high] XMN2 1.00/0.00/1.00; mirror_load[high] XMN1 1.00/0.00/1.00 |
| ag-2460 | -0.011 | levels 0.59/0.95/0.29; levels_order 0.89/0.94/0.68; high_fanout VB3 0.00/1.00/0.00; high_fanout VOUT 0.00/1.00/0.00 | high_fanout VA 1.00/1.00/0.00 | tail_centred[high] XM11 1.00/0.00/1.00; mirror_load[high] XM18 1.00/0.00/1.00 |
| i2n-1347 | -0.013 | diff_pair[medium] XQ4,XQ11 0.00/1.00/0.00 | cascode[low|series] XQ4,XQ5 1.00/1.00/0.00; feedback XQ6 1.00/1.00/0.00 | feedback XQ4 1.00/0.00/1.00; feedback XQ7 1.00/0.00/1.00; feedback XQ11 1.00/0.00/1.00 |
| ag-1446 | -0.021 | - | - | port_dir[in] VCONT1 1.00/0.00/1.00 |
| ag-2334 | -0.021 | - | branch 1.00/1.00/0.00; high_fanout GATE 1.00/1.00/0.00 | tail_centred[high] XM2 1.00/0.00/1.00; mirror[medium|one] XM7 1.00/0.00/1.00 |
| ar-2393 | -0.062 | diff_pair[medium] XMR4,XMC4 0.00/1.00/0.00; tail_centred[high] XMB23 0.00/1.00/0.00; tail[medium] XMR3 0.00/1.00/0.00; high_fanout VCMFB 0.00/1.00/0.00 | cascode[medium|shared] XMR1,XMR2 1.00/1.00/0.00; cascode[low|shared] XMR2,XMR1 1.00/1.00/0.00; branch 1.00/1.00/0.67; levels 0.84/0.76/0.64 | branch 0.67/0.33/0.67; branch 0.67/0.33/0.67 |
| ag-2455 | -0.176 | diff_pair[medium] XM12,XM13 0.00/1.00/0.00; signal_path[topology] 0.75/1.00/0.75 | diff_pair[medium] XMD4,XMD3 1.00/1.00/0.00; tail[medium] XMD1 1.00/1.00/0.00; cascode[medium|shared] XM28,XM32 1.00/1.00/0.00; signal_path[topology] 1.00/1.00/0.50; feedback XMD1 1.00/1.00/0.00 | - |

- Wins (19): the brief draft followed a statement the official drawing does not follow in 12; the stack-level rows in
  9 of them (ag-972, ar-6206, i2n-1733, amsnet-642, i2n-1732, ag-1546, ag-2456, ag-1211, ag-1324); labels on high
  fan-out or "bias line" nets in 6 (ag-1474, ag-1546, ag-2533, ag-2456, ag-1211, ag-1324); "draw it like a rail"
  (VIN) in 2 (ag-1211, ag-1324); a medium-confidence pair or tail drawn by its rule in 2 (ag-1211, ag-1546's
  several-output mirror with its reference at an end). In 7 wins (ar-2052, ag-2580, amsnet-607, ar-510, ag-1077,
  ag-1758, ct-013) no statement separates the two drafts: re-draw noise or something the claims do not see.
- Losses (6): in 5 the nobrief draft broke structures the brief draft and the official drawing share (high tails
  centred: ag-2460, ag-2334; mirror loads: ag-2460; cascodes: ar-2393, i2n-1347, ag-2455; feedback outside the path:
  i2n-1347, ag-2455; ag-2455's medium pair XMD4 / XMD3 with its tail); ag-1446 differs by one port side. The brief
  draft also followed medium-confidence pairs the official does not draw as pairs in 3 losses (ar-2393, i2n-1347,
  ag-2455).

**Per-claim precision dev-wide** (official drawings, hold-out families excluded; rates.brief_* in
learned_conventions.json): see the table in LLM_DESIGN R5 "Why the brief hurt". The low ones: stack levels as rows
36% (48,105 pairs), branch as a column 54% per step, feedback outside the forward path 37%, rail-like drawn as a rail
25%, high fan-out labelled 24%, "bias line" labelled 0%, port-direction side 41% (in) / 45% (out), function
hypotheses RF / LC 50%, current mirror / bias 43%, logic 30% (all functions 71%); medium tails centred 39%; mirrors
with several outputs: reference at an end 57% (high) / 26% (medium). High: diff pair high 94%, tail high 97% / 85%,
mirror load 91%, mirror one output 79-96% in a row, cross-coupled 89%, inverter 92%, signal path left to right 83%.

Reading:
1. The measured cause is the stack-level line: a list the drafts turn into rows that designers do not draw (36%),
   the term it costs (row_ari) is the term that moved most, and it explains 9 of the 19 wins.
2. Several smaller statements point the same way (rails, labels for high fan-out / bias nets, port sides,
   misrecognised functions) and are imprecise dev-wide.
3. The structure statements carry the brief's value: the 5 structure-related losses, and the diff pairs drawn as
   pairs more often with the brief. The redesign keeps them, with their measured rates.
4. Length is not the cause: the brief is 10-16% of the request and hurts most on simple circuits, where it is
   shortest; a fifth to a third of it repeats the netlist.

## 2026-11-18: R5 part 3, the redesigned brief (version 2), offline

No model calls. n2s.studio.brief2 (design and final texts: LLM_DESIGN R5 "The redesigned brief"); scripts/r7/
analyze_r5.py --part3 -> results/r7/r5_brief.json "brief_v2" (each probe30 pair: version-1 and version-2 brief, the
saved draft_only request with the brief replaced, every version-1 statement with its dev rate and its fate in
version 2).

**Lengths** (characters; means per tier; the request is the saved draft_only request with only the brief changed)

| tier | brief v1 | brief v2 | change | request v1 | request with brief v2 |
|---|---|---|---|---|---|
| simple | 1,693 | 1,311 | -23% | 18,047 | 17,665 |
| medium | 3,837 | 2,548 | -34% | 29,067 | 27,779 |
| complex | 5,979 | 4,700 | -21% | 38,191 | 36,912 |

**Statements per pair and their precision** (drawing statements as n2s.studio.briefclaims counts them; dev rate of
the implied drawing at the statement's qualifier)

| tier | statements v1 | v2 | below 70%, v1 (no rate given) | below 70%, v2 (rate given) | mean rate v1 | v2 |
|---|---|---|---|---|---|---|
| simple | 10.0 | 4.3 | 5.4 | 0.6 | 0.63 | 0.81 |
| medium | 23.8 | 11.1 | 14.8 | 3.1 | 0.58 | 0.78 |
| complex | 43.7 | 26.8 | 24.8 | 8.9 | 0.58 | 0.75 |

Per kind (probe30 instances v1 -> v2, mean dev rate): levels 29 -> 0 (0.36), levels order 29 -> 0 (0.75), branch 89
-> 0 (0.54), high fan-out 152 -> 0 (0.24), bias line 14 -> 0 (0.00), port direction 34 -> 0 (0.42), function 40 ->
34 (0.76), rail-like 7 -> 7 as facts (0.25), feedback 20 -> 20 (0.37, stated), signal path 49 -> 49 (0.83);
structures all kept: diff pair 28 (0.79), tail 38 (rail side 0.90, centred 0.75), mirror 33 (one row 0.89,
reference at an end 0.85), mirror load 22 (0.91), cascode 69 (0.60), bias branch 32 (0.78), others 19.

**The implicated statements of the 19 + 6 pairs in version 2**

| pair | nobrief - brief | implicated (brief draft followed it, official not): in version 2 | brief helped (official too): in version 2 |
|---|---|---|---|
| ag-972 | +0.288 | levels: gone; levels_order: gone | - |
| ar-2052 | +0.143 | - | - |
| ag-2580 | +0.124 | - | mirror_load[high] XM19: kept, 91% stated; branch: gone |
| ar-6206 | +0.120 | levels: gone | - |
| i2n-1733 | +0.119 | levels: gone; levels_order: gone | port_dir[out] Vc: gone |
| amsnet-642 | +0.110 | signal_path[names]: kept, 83% stated; levels: gone | - |
| amsnet-607 | +0.073 | - | - |
| ag-1474 | +0.062 | high_fanout X: gone | levels: gone; high_fanout VZ: gone |
| ar-510 | +0.055 | - | - |
| ag-1077 | +0.041 | - | - |
| ag-1758 | +0.041 | - | levels_order: gone |
| i2n-1732 | +0.038 | levels: gone | - |
| ag-1546 | +0.033 | mirror_ref_end[medium|several] XM11: kept, 26% stated; bias_branch[medium] XM11: kept, 79% stated; levels: gone; high_fanout n1: gone; high_fanout VB2: gone; bias_line n1: gone | - |
| ag-2533 | +0.032 | high_fanout n3: gone; bias_line n3: gone | tail_centred[high] XM11: kept, 85% stated; tail_centred[high] XMD2: kept, 85% stated |
| ag-2484 | +0.017 | levels_order: gone | - |
| ag-2456 | +0.009 | levels: gone; levels_order: gone; high_fanout VOUT: gone | high_fanout VG2: gone; high_fanout VC: gone |
| ct-013 | +0.006 | - | - |
| ag-1211 | +0.006 | diff_pair[medium] XM17,XM19: kept, 75% stated; tail_centred[medium] XM5: kept, 39% stated; branch: gone; levels: gone; rail_like VIN: a fact, 25% stated; high_fanout VP: gone; port_dir[in] VCONT5: gone | branch: gone; port_dir[in] VCONT2: gone; port_dir[in] VCONT4: gone |
| ag-1324 | +0.002 | levels: gone; rail_like VIN: a fact, 25% stated; high_fanout VP: gone | mirror[high|several] XMP11: kept, 63% stated; levels_order: gone; high_fanout VB3: gone |
| ag-2460 | -0.011 | levels: gone; levels_order: gone; high_fanout VB3: gone; high_fanout VOUT: gone | high_fanout VA: gone |
| i2n-1347 | -0.013 | diff_pair[medium] XQ4,XQ11: kept, 75% stated | cascode[low|series] XQ4,XQ5: kept, 68% stated; feedback XQ6: kept, 37% stated |
| ag-1446 | -0.021 | - | - |
| ag-2334 | -0.021 | - | branch: gone; high_fanout GATE: gone |
| ar-2393 | -0.062 | diff_pair[medium] XMR4,XMC4: kept, 75% stated; tail_centred[high] XMB23: kept, 85% stated; tail[medium] XMR3: kept, 67% stated; high_fanout VCMFB: gone | cascode[medium|shared] XMR1,XMR2: kept, 56% stated; cascode[low|shared] XMR2,XMR1: kept, 56% stated; branch: gone; levels: gone |
| ag-2455 | -0.176 | diff_pair[medium] XM12,XM13: kept, 75% stated; signal_path[topology]: kept, 83% stated | diff_pair[medium] XMD4,XMD3: kept, 75% stated; tail[medium] XMD1: kept, 67% stated; cascode[medium|shared] XM28,XM32: kept, 56% stated; signal_path[topology]: kept, 83% stated; feedback XMD1: kept, 37% stated |

Counts over the 19 + 6 pairs: of the 42 implicated statements, 29 are gone (stack levels 10, levels order 5, high
fan-out 10, bias line 2, branch 1, port direction 1), 2 are facts with their rate (rail-like VIN), 11 are kept with
their rate stated (medium pairs 4 at 75%, tails 3 at 39-85%, signal paths 2 at 83%, a several-output mirror's
reference at 26%, a bias leg at 79%). Of the statements the brief draft followed with the official drawing in the 6
losses, the structures, signal paths and feedback are kept with their rates (cascodes 56-82%, the medium pair XMD4 /
XMD3 and its tail 75% / 67%, feedback 37%); branch lines (ag-2334, ar-2393), a stack-level list (ar-2393) and high
fan-out nets (ag-2460, ag-2334) are gone.

Live check for the lead (no model call made here): draft_only (version 2, the default) vs draft_only-briefv1 vs
draft_only-nobrief on probe30; mechanism: same-level devices in one row (version 1 0.70, no brief 0.56, official
0.41).

## 2026-11-18: R5 part 4, the prior hints pruned, offline

No model calls. The hold-out prior (models/r7/layout_prior_devholdout.pkl, the dev runs' prior) proposes on every
dev_confirm90 pair (the hold-out families) and on probe30 (a subset); the probe30 proposals equal the saved ones of
the knob runs on 30 / 30 pairs. Each shown decision is checked against the official drawing: relations as the prior
reads drawings (n2s.prior.reference_slots / rel_labels, tie 0.35 pitch; mirror-free x gives the same numbers),
orientation by gate side, label nets by label_nets, port sides on the device extent. scripts/r7/analyze_r5.py
--part4 -> results/r7/r5_hints.json.

| set | version | decisions shown | precision | relation | x / y | orientation | label | port side | characters per pair |
|---|---|---|---|---|---|---|---|---|---|
| dev_confirm90 | v1 (every kind, 90 lines) | 5,468 | 88.0% | 92.2% (4,696) | 87.0% / 93.9% | 65.1% (361) | 69.1% (136) | 51.9% (258) | 5,319 |
| | v2 (relations p >= 0.85) | 3,831 (70.1%) | **95.5%** | 95.5% | 95.1% / 95.5% | - | - | - | 3,489 |
| probe30 | v1 | 1,943 | 89.3% | 94.8% (1,638) | 87.1% / 96.7% | 60.4% (154) | 66.7% (66) | 52.4% (84) | 5,758 |
| | v2 | 1,525 (78.5%) | **96.7%** | 96.7% | 98.0% / 96.5% | - | - | - | 4,168 |

By tier (dev_confirm90, v1 -> v2): kept lines simple 48.3%, medium 60.0%, complex 85.3%; precision 86.0 -> 96.9%,
86.3 -> 94.7%, 90.0 -> 95.8%; characters 2,002 -> 931, 6,319 -> 3,637, 7,637 -> 5,899; pairs without any hint 1 / 2 /
1. Relation precision by confidence bin (all relations of the proposals, dev_confirm90): 0.70-0.80 74.3% (3,734),
0.80-0.85 82.5% (1,620), 0.85-0.90 87.3% (1,574), 0.90-0.95 91.6% (1,874), 0.95-1.00 97.4% (2,846).

Reading: the dropped hints are the imprecise ones (orientation 65%, labels 69%, port sides 52%, relations below 0.85
at 74-83%); the kept ones are right 19 times in 20, and the header now says so (prompts.HINT_PRECISION "95%"). The
live check is the same three-way run as for the brief (draft_only vs draft_only-hintsv1 vs draft_only-noprior).

## 2026-11-18: R5 part 5, exemplars sharpened; the whole request before / after, offline

No model calls. scripts/r7/analyze_r5.py --part5 -> results/r7/r5_requests.json: every probe30 and dev_confirm90
request rebuilt with the code's own functions (house rules, brief, hold-out prior proposal and hints, exemplars,
drivers.exemplar_section, prompts.draft_request), at version 1 and at the R5 defaults; the version-1 rebuild equals the
saved b0577d19 draft_only request on 30 / 30 probe pairs.

**Exemplars** (default: similarity >= 0.6, the top one transferred onto the query's devices)

| set | close exemplar (>= 0.6) | transfer shown | coverage mean (min) | top grid devices, v1 (exemplar names, cut 30) / v2 (your names) / your devices | top grid cut at 30 in v1 |
|---|---|---|---|---|---|
| probe30 | 21 / 30 (simple 7, medium 5, complex 9) | 21 | 0.94 (0.78) | 18.4 / 20.8 / 21.8 | 7 (ag-1211 34, ag-1324 35, ag-2334 32, ag-2455 43, ag-2456 43, ag-2460 42, ag-2484 38 devices now shown) |
| dev_confirm90 | 41 / 90 (15 / 11 / 15) | 41 | 0.94 (0.70) | 17.1 / 18.6 / 19.7 | 9 (+ ag-1223 37, ag-2526 38) |

The 9 probe pairs without a close exemplar (top similarity 0.50-0.59) get no exemplar section (v1 showed three grids
at any similarity).

**Whole request** (characters, means per tier; sections at version 1 -> R5 defaults)

| set | tier | request | brief | hints | exemplars | house rules |
|---|---|---|---|---|---|---|
| probe30 | simple | 18,047 -> 16,264 (-9.9%) | 1,857 -> 1,475 | 2,075 -> 1,178 | 1,126 -> 622 | 7,996 |
| | medium | 29,067 -> 24,007 (-17.4%) | 4,001 -> 2,712 | 7,523 -> 4,985 | 1,813 -> 579 | 7,996 |
| | complex | 38,191 -> 35,270 (-7.6%) | 6,143 -> 4,864 | 8,715 -> 7,352 | 3,075 -> 2,796 | 7,996 |
| dev_confirm90 | simple | 18,531 -> 16,394 (-11.5%) | 1,886 -> 1,519 | 2,348 -> 1,257 | 1,123 -> 445 | 7,996 |
| | medium | 26,914 -> 21,887 (-18.7%) | 3,512 -> 2,402 | 6,665 -> 3,951 | 1,666 -> 462 | 7,996 |
| | complex | 34,645 -> 30,029 (-13.3%) | 5,464 -> 3,756 | 7,983 -> 6,224 | 2,652 -> 1,503 | 7,996 |

(Section sizes include their headers; the netlist, symbol table, attributes and file format are unchanged.)

What only a live run can show: whether the shorter, rate-bound brief keeps the structure benefit without the row pull
(mechanism: same-level devices in one row, 0.70 with v1, 0.56 without a brief, official 0.41), whether Claude follows
the transferred arrangement (mechanism: share of devices in their transferred row and column), and whether the pruned
hints change anything. Arms: draft_only vs draft_only-briefv1 vs draft_only-nobrief (and -hintsv1 / -exv1) on
probe30, in a fresh out-root.

## 2026-11-18: R6 / R8 / R9, the house-rule, brief and convention batch (offline; code eb35be53 and 8dc42c4a)

No model calls. Inputs: the live knob records (<main>/runs/r7/dev/draft_only*.jsonl, llm_direct.jsonl, code b0577d19,
read only) re-scored under DF-X v2 in runs/r5_dfx2 (R5 part 1), their scored drawings, the dev official drawings
(learn_conventions, 2,392 drawings, hold-out families excluded). scripts/r7/analyze_r6.py -> results/r7/r6_rules.json
(the pre-batch learned_conventions.json and house_rules.md are the R5 commit's, 96d50e89).

### Part 1: draft_only-norules against draft_only (dev_probe30, 30 / 30 pairs, one live draft per pair and arm)

| DF-X | means | difference [95% CI] | W/T/L | Wilcoxon p |
|---|---|---|---|---|
| v2 | 0.665 -> 0.629 | **-0.0366 [-0.0656, -0.0076]** | 8/4/18 | 0.019 |
| v1 | 0.647 -> 0.613 | -0.0333 [-0.0636, -0.0039] | 9/2/19 | 0.034 |

By tier (v2; v1 within 0.004): simple +0.003 [-0.033, +0.043] 2/4/4, medium **-0.066 [-0.109, -0.022]** 3/0/7,
complex -0.047 [-0.098, +0.003] 3/0/7. By type (v2, n >= 4): power -0.044 [-0.089, -0.003] 4/0/8 (n=12),
reference_bias -0.078 [-0.090, -0.060] 0/0/4 (n=4), amplifier -0.037 [-0.103, +0.020] 2/2/3 (n=7). By source:
analoggenie -0.046 [-0.078, -0.012] 4/0/11 (n=15), analogretriever -0.013 [-0.087, +0.054] 2/3/3 (n=8), image2net
-0.061 (n=3), amsnet -0.009 (n=2). Terms (v2, draft_only -> -norules): row_ari 0.479 -> 0.547, col_ari 0.592 -> 0.563,
tau_y 0.730 -> 0.706, orient_inv 0.760 -> 0.770, pair_recall 0.523 -> 0.333, port_side 0.769 -> 0.705, label_f1
0.699 -> 0.583; crossings 0.30 -> 0.00, bends 10.1 -> 6.3.

**Removing the house rules hurts**, so they are not redesigned from scratch; the batch keeps their structure and
binds every convention rule to its rate. Which rules carry the value: each house rule measured on each arm's scored
drawing with learn_conventions.pair_stats (the code that fits the official rates), pooled over the 30 probe pairs
(instances in brackets), with a pair-cluster bootstrap 95% CI of -norules - draft_only (2,000 resamples, seed 0):

| rule | measure | official | draft_only | -norules | -nobrief | llm_direct | -norules - draft_only |
|---|---|---|---|---|---|---|---|
| H1.1 | structure_no_intruder | 0.83 (205) | 0.77 (205) | 0.78 (205) | 0.78 (205) | 0.76 (205) | [-0.04, +0.06] |
| H1.2 | inputs_left_of_outputs | 1.00 (10) | 1.00 (11) | 1.00 (10) | 1.00 (11) | 1.00 (11) | [+0.00, +0.00] |
| H1.2 | brief_signal_path_ltr_step | 0.84 (67) | 0.84 (67) | 0.81 (67) | 0.79 (67) | 0.82 (67) | [-0.11, +0.05] |
| H1.4 | current_flows_down | 0.91 (442) | 0.94 (442) | 0.94 (442) | 0.92 (442) | 0.92 (442) | [-0.04, +0.04] |
| H1.4 | pmos_above_nmos | 0.91 (403) | 0.89 (403) | 0.95 (403) | 0.94 (403) | 0.93 (403) | [-0.01, +0.15] |
| H2.1 | nmos_drain_up | 1.00 (207) | 1.00 (209) | 1.00 (209) | 1.00 (209) | 1.00 (209) | [+0.00, +0.00] |
| H2.1 | pmos_source_up | 1.00 (182) | 1.00 (197) | 1.00 (197) | 1.00 (197) | 0.99 (197) | [+0.00, +0.00] |
| H2.1 | mos_rail_consistent | 1.00 (187) | 1.00 (188) | 1.00 (188) | 1.00 (188) | 1.00 (188) | [+0.00, +0.00] |
| H2.1 | clocked_pass_horizontal | 0.00 (2) | 0.00 (2) | 0.00 (2) | 0.00 (2) | 0.00 (2) | - |
| H2.1 | mos_horizontal | 0.04 (406) | 0.00 (406) | 0.00 (406) | 0.00 (406) | 0.00 (406) | [+0.00, +0.00] |
| H2.2 | gate_faces_net | 0.66 (324) | 0.65 (329) | 0.57 (330) | 0.63 (323) | 0.61 (324) | [-0.15, -0.03] |
| H2.3 | vertical_twoterm@shunt | 1.00 (46) | 1.00 (46) | 1.00 (46) | 1.00 (46) | 1.00 (46) | [+0.00, +0.00] |
| H2.3 | twoterm_rail_end_outward | 1.00 (47) | 1.00 (47) | 1.00 (47) | 1.00 (47) | 1.00 (47) | [+0.00, +0.00] |
| H2.3 | horizontal_twoterm@series | 0.30 (79) | 0.22 (79) | 0.14 (79) | 0.20 (79) | 0.15 (79) | [-0.15, +0.00] |
| H2.3 | vertical_res | 0.83 (88) | 0.85 (88) | 0.89 (88) | 0.85 (88) | 0.88 (88) | [-0.02, +0.09] |
| H2.3 | vertical_cap | 0.81 (32) | 0.94 (32) | 1.00 (32) | 0.97 (32) | 0.97 (32) | [+0.00, +0.17] |
| H3.1 | diffpair_level_mirrored@high | 1.00 (5) | 1.00 (5) | 1.00 (5) | 1.00 (5) | 1.00 (5) | [+0.00, +0.00] |
| H3.1 | diffpair_level_mirrored@medium | 0.64 (22) | 0.59 (22) | 0.23 (22) | 0.50 (22) | 0.36 (22) | [-0.62, -0.13] |
| H3.2 | cat:diffpair_gates=outward | 0.73 (26) | 0.70 (27) | 0.42 (26) | 0.65 (26) | 0.52 (27) | [-0.50, -0.05] |
| H3.3 | tail_outside_pair@high | 0.87 (30) | 0.83 (30) | 0.87 (30) | 0.87 (30) | 0.83 (30) | [+0.00, +0.11] |
| H3.3 | tail_centred@high | 0.67 (30) | 0.40 (30) | 0.53 (30) | 0.47 (30) | 0.37 (30) | [-0.03, +0.31] |
| H3.4 | xcoupled_level_mirrored | 1.00 (3) | 1.00 (3) | 1.00 (3) | 1.00 (3) | 1.00 (3) | - |
| H3.5 | mirror_load_level | 1.00 (22) | 0.86 (22) | 0.91 (22) | 0.95 (22) | 1.00 (22) | [-0.17, +0.21] |
| H3.5 | mirror_load_ref_at_end | 0.91 (22) | 0.95 (22) | 0.95 (22) | 0.91 (22) | 0.95 (22) | [+0.00, +0.00] |
| H3.6 | cascode_same_col@series | 0.79 (28) | 1.00 (28) | 1.00 (28) | 0.96 (28) | 0.89 (28) | [+0.00, +0.00] |
| H3.6 | cascode_same_col@shared | 0.41 (41) | 0.39 (41) | 0.54 (41) | 0.41 (41) | 0.41 (41) | [+0.00, +0.35] |
| H3.7 | sym_mirrored@shared_gate | 0.83 (114) | 0.42 (108) | 0.17 (114) | 0.62 (102) | 0.48 (108) | [-0.49, -0.03] |
| H3.7 | sym_mirrored@shared_channel | 0.64 (76) | 0.42 (90) | 0.19 (80) | 0.38 (73) | 0.27 (83) | [-0.47, -0.01] |
| H3.7 | sym_inward@shared_gate | 0.71 (114) | 0.31 (108) | 0.11 (114) | 0.45 (102) | 0.38 (108) | [-0.39, -0.03] |
| H3.7 | sym_outward@shared_channel | 0.62 (76) | 0.34 (90) | 0.16 (80) | 0.37 (73) | 0.27 (83) | [-0.35, -0.03] |
| H4.1 | mirror_level@one_output | 0.92 (25) | 0.80 (25) | 1.00 (25) | 0.88 (25) | 0.84 (25) | [+0.00, +0.36] |
| H4.1 | mirror_level@distribution | 0.83 (6) | 0.83 (6) | 0.83 (6) | 0.83 (6) | 0.83 (6) | [+0.00, +0.00] |
| H4.1 | mirror_ref_at_end | 0.79 (33) | 0.97 (33) | 0.94 (33) | 0.94 (33) | 0.94 (33) | [-0.07, +0.00] |
| H4.1 | mirror_ref_left_given_end | 0.69 (26) | 0.72 (32) | 0.81 (31) | 0.77 (31) | 0.74 (31) | [-0.08, +0.25] |
| H4.2 | bias_diode_at_end | 0.69 (32) | 0.84 (32) | 0.81 (32) | 0.81 (32) | 0.84 (32) | [-0.09, +0.00] |
| H4.2 | cat:bias_diode_position=left | 0.50 (32) | 0.62 (32) | 0.66 (32) | 0.59 (32) | 0.69 (32) | [-0.09, +0.19] |
| H5.2 | brief_feedback_outside | 0.50 (20) | 0.35 (20) | 0.45 (20) | 0.40 (20) | 0.40 (20) | [-0.19, +0.32] |
| H5.2 | bridge1_beside_stage | 0.89 (9) | 0.67 (9) | 0.44 (9) | 0.67 (9) | 0.56 (9) | [-0.50, +0.33] |
| H6.1 | lab:by_class:internal | 0.01 (191) | 0.21 (191) | 0.54 (191) | 0.17 (191) | 0.35 (191) | [+0.14, +0.47] |
| H6.1 | lab:by_class:in | 0.26 (19) | 0.68 (19) | 0.79 (19) | 0.47 (19) | 0.47 (19) | [+0.00, +0.23] |
| H6.1 | lab:by_class:out | 0.13 (31) | 0.35 (31) | 0.48 (31) | 0.29 (31) | 0.39 (31) | [+0.00, +0.29] |
| H6.1 | lab:by_class:bias | 0.49 (39) | 0.90 (39) | 0.95 (39) | 0.79 (39) | 0.72 (39) | [-0.05, +0.15] |
| H6.1 | lab:by_class:other | 0.76 (62) | 0.79 (62) | 0.90 (62) | 0.71 (62) | 0.68 (62) | [+0.00, +0.23] |
| H6.2 | lab:by_class_span:named/far | 0.73 (101) | 0.90 (91) | 0.96 (98) | 0.81 (99) | 0.85 (92) | [-0.00, +0.13] |
| H6.2 | lab:by_class_span:named/near | 0.06 (52) | 0.45 (62) | 0.56 (55) | 0.28 (54) | 0.25 (61) | [+0.02, +0.24] |
| H6.3 | lab:by_class:clk | 1.00 (2) | 1.00 (2) | 1.00 (2) | 1.00 (2) | 1.00 (2) | - |
| H6.4 | label_only_over_half | 0.00 (30) | 0.03 (30) | 0.17 (30) | 0.03 (30) | 0.13 (30) | [+0.00, +0.30] |
| H6.5 | lab:by_class:rail_ground | 0.81 (27) | 0.93 (27) | 0.96 (27) | 0.96 (27) | 0.96 (27) | [-0.07, +0.15] |
| H6.5 | lab:by_class:rail_supply | 0.44 (18) | 0.83 (18) | 0.72 (18) | 0.83 (18) | 0.89 (18) | [-0.33, +0.11] |
| H7.1 | side:port_in=L | 0.35 (20) | 0.40 (20) | 0.60 (20) | 0.40 (20) | 0.35 (20) | [-0.10, +0.50] |
| H7.1 | side:port_out=R | 0.74 (27) | 0.71 (28) | 0.71 (28) | 0.74 (27) | 0.74 (27) | [-0.14, +0.15] |
| H7.1 | gate_port_nearest_edge | 0.62 (84) | 0.45 (82) | 0.28 (82) | 0.57 (82) | 0.46 (82) | [-0.33, -0.01] |
| H7.1 | gate_port_inside | 0.17 (84) | 0.23 (82) | 0.04 (82) | 0.23 (82) | 0.24 (82) | [-0.31, -0.09] |
| H7.2 | cat:diffpair_inputs_sides=opposite_LR | 0.50 (2) | 0.00 (2) | 0.00 (2) | 0.00 (2) | 0.00 (2) | - |
| H7.3 | side:marker_supply=T | 0.65 (40) | 0.73 (215) | 0.92 (49) | 0.70 (210) | 0.71 (184) | [+0.07, +0.37] |
| H7.3 | side:marker_ground=B | 0.66 (140) | 0.40 (279) | 0.44 (18) | 0.45 (221) | 0.35 (130) | [-0.01, +0.12] |
| H5.3/H8 | dist:crossings_per_device | 0.08 | 0.02 | 0.00 | 0.02 | 0.02 | [-0.03, -0.01] |
| H5.3/H8 | dist:bends_per_device | 0.65 | 0.68 | 0.46 | 0.83 | 0.62 | [-0.42, -0.05] |
| H5.3/H8 | dist:util | 0.33 | 0.17 | 0.14 | 0.16 | 0.18 | [-0.05, -0.01] |
| H5.3/H8 | dist:strip | 1.78 | 2.91 | 2.61 | 2.51 | 2.42 | [-0.81, +0.12] |

(H6.5 / H7.3: the bracket of the marker rows is the number of markers drawn: 215 supply symbols in the 30 draft_only
drafts, 49 without the rules, 40 official; ground 279 / 18 / 140.)

Reading:
1. What the rules do: mirroring (H3.7 measures, shared gate mirrored 0.42 vs 0.17 without the rules; official
   0.83), medium-confidence pairs (0.59 vs 0.23; 0.64), input pairs outward (0.70 vs 0.42; 0.73), gates toward their
   net (0.65 vs 0.57; 0.66), labels (internal nets 0.21 vs 0.54; 0.01; label-only must-fix 1 vs 5 drafts; 0),
   gate-only ports on their nearest edge (0.45 vs 0.28; 0.62). That is the pair_recall, label_f1 and port_side loss
   of -norules.
2. Where the drafts follow a rule more than the designers do (over-applied): supply markers (215 vs 40; supply nets
   in pieces 0.83 vs 0.44: the old H6.5 asked for local supply symbols at each pin), cascodes on a series node in one
   column (1.00 vs 0.79), mirror references at an end (0.97 vs 0.79), bias legs outside their users (0.84 vs 0.69),
   named nets between near devices labelled (0.45 vs 0.06). Tails centred are under-applied (0.40 vs 0.67; 0.53
   without the rules).
3. What Claude does without being told (no difference): channel orientation, inputs left of outputs, current flowing
   down, two-terminal parts on a rail vertical with the rail end outward, tails on the rail side.
4. Both drafts and LLM-direct spread the drawing (utilisation 0.17 vs 0.33 official, strip 2.9 vs 1.8) with or
   without the rules.

### Part 2 (R9): learned-convention keys, dev-wide per source (learned_conventions.json regenerated with --no-index)

67 keys added; **no existing rate moved** (every old count identical; three desc strings now name H1.2 instead of the
dropped H5.1). The rates the batch uses (k / n; per source k / n):

| key | dev | analoggenie | analogretriever | image2net | amsnet | used |
|---|---|---|---|---|---|---|
| clocked_pass_horizontal | 199 / 232 (86%) | 172 / 192 | 17 / 18 | 4 / 16 | 6 / 6 | H2.1 exception |
| pass_mos_horizontal@not_clocked | 390 / 4,632 (8%) | 333 / 3,335 | 23 / 454 | 24 / 458 | 5 / 329 | H2.1 contrast |
| mos_horizontal | 610 / 10,964 (6%) | | | | | (Claude 0 / 406 on probe30) |
| vertical_twoterm@shunt | 4,138 / 4,327 (96%) | 1,209 / 1,236 | 1,763 / 1,849 | 828 / 883 | 292 / 309 | H2.3 |
| twoterm_rail_end_outward | 4,114 / 4,249 (97%) | 1,202 / 1,232 | 1,735 / 1,813 | 846 / 866 | 286 / 292 | H2.3 |
| horizontal_cap@series | 1,064 / 1,598 (67%) | 341 / 662 | 370 / 439 | 303 / 424 | 35 / 55 | H2.3 |
| horizontal_res@series | 1,142 / 2,614 (44%) | 158 / 862 | 592 / 930 | 314 / 710 | 68 / 98 | H2.3 |
| cascode_same_col@series | 524 / 771 (68%) | 307 / 523 | 91 / 106 | 76 / 85 | 45 / 51 | H3.6 |
| cascode_same_col@shared | 511 / 919 (56%) | 382 / 668 | 63 / 125 | 42 / 85 | 20 / 29 | H3.6 |
| mirror_level@one_output | 658 / 723 (91%) | 486 / 549 | 63 / 64 | 58 / 59 | 42 / 42 | H4.1 |
| mirror_level@distribution | 113 / 159 (71%) | 80 / 121 | 11 / 11 | 19 / 24 | 2 / 2 | H4.1 |
| mirror_level@local | 77 / 81 (95%) | 64 / 68 | 9 / 9 | 3 / 3 | - | - |
| structure_no_intruder | 5,010 / 6,091 (82%) | 3,427 / 4,293 | 660 / 735 | 535 / 654 | 316 / 333 | H1.1 |
| gate_port_nearest_edge | 1,690 / 3,033 (56%) | 960 / 1,839 | 335 / 541 | 143 / 277 | 238 / 347 | H7.1 |
| gate_port_inside | 607 / 3,033 (20%) | 442 / 1,839 | 73 / 541 | 48 / 277 | 36 / 347 | H7.1 |
| bridge1_beside_stage | 163 / 169 (96%) | 58 / 62 | 35 / 35 | 29 / 31 | 33 / 33 | H5.2, brief |
| bridge1_horizontal / _outside | 115 / 169 (68%), 101 / 160 (63%) | | | | | not used (no orientation cue) |
| sympair_level_mirrored@gate | 348 / 442 (79%) | 220 / 287 | 48 / 59 | 46 / 59 | 31 / 34 | brief |
| sympair_level_mirrored@gate+channel / @channel | 213 / 325 (66%), 125 / 310 (40%) | | | | | not used |
| mirror_mirrored (per output) | 1,015 / 1,279 (79%); one output 89%, several 67% (medium several 61%, high several 74%) | 746 / 984 | 107 / 115 | 104 / 121 | 46 / 46 | brief, >= 70% only |
| mirror_load_mirrored | 421 / 500 (84%) | 345 / 406 | 33 / 35 | 29 / 37 | 8 / 12 | brief |
| converter_hyp_type_ok | 85 / 97 (88%) | 82 / 92 | - | 3 / 5 | - | brief hypothesis |
| converter_inductor_horizontal | 93 / 102 (91%) | 90 / 96 | - | 3 / 6 | - | brief hypothesis |
| converter_train_ltr_step / _ltr | 106 / 204 (52%), 47 / 102 (46%) | 99 / 192 | - | 7 / 12 | - | not used |
| latch_stacked | 19 / 31 (61%); comparators 10 / 16 | 14 / 25 | - | 2 / 3 | 1 / 1 | no type rule |
| bandgap_core_left (left third) | 136 / 227 (60%) | 124 / 156 | 4 / 45 | 7 / 25 | - | no type rule |
| ldo_two_or_more_bands | 9 / 53 (17%) | 9 / 45 | 0 / 3 | 0 / 3 | 0 / 2 | no type rule |

Categorical: latch position above 42%, right 29%, below 19% (31); bandgap core third left 60%, middle 37%, right 3%
(227; analogretriever middle 84%); LDO pass device right of the error amplifier 81% (47, 43 AnalogGenie); capacitor
arrays (3+ capacitors on one net) row 13%, column 9%, other 78% (54); gate-only port side L 40%, inside 20%, T 16%,
R 13%, B 11% (3,033). Labels: supply nets in pieces by drawing size 17% (<= 10 devices, 708) / 38% (11-25, 399) / 51%
(> 25, 136), ground 84% / 83% / 89%; named nets by span (rows + columns, 4 or more = far): bias far 83% (538) / near 28%
(491), other far 56% (1,562) / near 7% (1,027), clocks 81% / 55%, inputs 26% / 4%, outputs 12% / 0.1%.

Type rules written: none beyond the clocked pass switch (H2.1), whose 86% rests mostly on AnalogGenie (image2net
4 / 16 keep them upright). Latch axis (61%), bandgap core side (AnalogGenie 79%, analogretriever 9%), LDO bands (one
band 83%) and capacitor arrays (no majority) do not pass.

### Part 3 (R6): the house rules before / after

Rendered: **7,981 -> 8,536 characters (+555, +7.0%)**, 36 -> 32 rules; sha d8366a9d0b6ac366 -> f09c1aff7ad66030;
every placeholder bound (0 n/a); every H1-H7 rule carries a rate (H8.4, H9.x are a defect definition and the review
procedure). Per rule (characters of the rendered line, before -> after): H1.1 193 -> 221, H1.2 224 -> 319 (absorbs
H5.1, 166), H1.3 116 -> 0, H2.1 254 -> 455, H2.3 281 -> 264, H3.6 193 -> 322, H3.7 0 -> 513, H4.1 223 -> 233, H4.2
146 -> 164, H4.3 104 -> 0, H5.2 172 -> 300, H6.2 265 -> 310, H6.3 117 -> 141, H6.4 137 -> 151, H6.5 225 -> 555, H7.1
231 -> 307, H7.2 261 -> 205, H7.3 111 -> 159, H7.4 169 -> 0, H8.1 215 -> 273, H8.3 121 -> 0, H8.4 232 -> 199, H9.2
419 -> 239; header paragraph 664 -> 476. Added text +1,717, of which H3.7 +513 (drafts mirror 0.42 vs official
0.83), H6.5 +330 (supply markers 215 vs 40), H2.1 +201 (Claude 0 of 406 MOS sideways, official clocked switches 86%
horizontal), H3.6 +129 (series cascodes over-applied, 1.00 vs 0.79), H5.2 +128, H1.2 +95 (H5.1's rate), the rest
rates added to existing rules (+321); given back: dropped and shortened rules -962 (H1.3, H4.3, H5.1, H7.4, H8.3,
H7.2, H8.4, H9.2, H2.3), header -188, the H5 heading -12. Rule texts and rates: LLM_DESIGN R6 / R8 / R9.

**Whole requests** (characters of the user message, means; before = the R5 state, i.e. old rules and the brief
without R8, equal to R5 part 5's figures):

| set | tier | draft_only before -> after | LLM-direct before -> after |
|---|---|---|---|
| probe30 | simple | 16,264 -> 16,855 (+591) | 12,606 -> 13,160 (+554) |
| | medium | 24,007 -> 24,654 (+647) | 15,347 -> 15,902 (+555) |
| | complex | 35,270 -> 36,222 (+952) | 19,874 -> 20,429 (+555) |
| dev_confirm90 | simple | 16,394 -> 16,972 (+578) | 12,789 -> 13,344 (+555) |
| | medium | 21,887 -> 22,556 (+669) | 14,687 -> 15,242 (+555) |
| | complex | 30,029 -> 30,809 (+780) | 18,162 -> 18,717 (+555) |

### Part 4 (R8): brief additions

Added (dev precision >= 0.70, checked at run time): common-gate pairs (79%), mirror / mirror-load "as mirror images"
per qualifier (one output 86-90%, high several 74%, mirror loads 84%; medium several-output mirrors 61%: left out),
stage-bridging passives (96%, control 65%), the switching-converter hypothesis (recognition 88%, inductor horizontal
91%; left to right 52% is not stated). Not added: gate+channel (66%) and shared-channel (40%) symmetric pairs, any
orientation cue for bridging passives (horizontal 68%, outside the path 63%), the converter's direction. Brief length
(characters, means; R5 brief -> with R8): probe30 simple 1,311 -> 1,347 (2 of 10 pairs get an item), medium 2,548 ->
2,640 (4 / 10), complex 4,700 -> 5,097 (8 / 10, 1.9 items); dev_confirm90 1,355 -> 1,379 (4 / 30), 2,238 -> 2,352
(12 / 30), 3,592 -> 3,817 (17 / 30, 1.1 items). The converter hypothesis fires on 6 dev_confirm90 pairs (power:
ag-1211, ag-1223, ag-1324, ag-1444, ag-1446; RF: ag-591) and on 97 dev circuits outside them (85 power).

What only a live run can show: whether the drafts mirror more (0.42 -> official 0.83), draw fewer supply symbols
(7.2 per draft -> 1.3), wire near named nets (0.45 -> 0.06) and lay clocked pass switches sideways, and what that does
to DF-X. Clean comparison: llm_direct with the new rules vs its dev records (old rules, sha d8366a9d0b6ac366) on
probe30 (only the rules differ); the draft arms need a fresh out-root (R5 and this batch both change their request).

## 2026-11-18: r7-llm review fixes (16 findings; offline, no model calls)

No model calls were made. Every number below is DF-X version 2, from saved drawings, saved results or drawings
re-staged offline (at most 2 workers, `N2S_CPSAT_WORKERS=1`). The statistics come from
`scripts/r7/analyze_review.py` (parts r3, r1, r1b, r2, dfx) and are written to `results/r7/review_fixes.json`.
Every paired comparison carries a bootstrap CI (2000 resamples, seed 0), W/T/L, and the exact sign and Wilcoxon p
(zeros dropped). From here on a difference is called significant only when at least 6 pairs differ and the Wilcoxon
p is below 0.05, whatever the bootstrap CI says (EXPERIMENT_PROTOCOL "Statistics").

**Verdicts**

| # | finding | verdict | what was done |
|---|---|---|---|
| 1 | W_ARRANGEMENT and other constants tuned in-sample on dev90 | confirmed | 60-pair check reported, constants recorded as dev90-tuned in the protocol, val confirmation pre-registered |
| 2 | hold-out leaves isomorphic dev pairs in the training data | confirmed (21 pairs; the review named 11) | hold-out extended to near duplicates; prior retrained, conventions regenerated, HINT_PRECISION re-measured; test |
| 3 | name terms override structure in the matcher | confirmed | named vs name-free assignment chosen by reference-free coherence; 2 regression tests |
| 4 | prefer_c is the default against the with-context evidence | confirmed | default C policy is now learned (`-copyprefer` is the knob); pre-registered |
| 5 | C labels the query's auto-named internal nets | confirmed (10 pairs, 17 nets) | filtered in transfer_plan; test; C re-drawn |
| 6 | analyze7 tabulates arms of different commits / rules | confirmed | refused unless `--allow-cross-version`, which the table names; test |
| 7 | "version-1 knobs send the b0577d19 request" | confirmed | statement corrected (house rules differ); no -rulesv1 knob added |
| 8 | B''s gain rewards mirroring as such | confirmed, with a nuance | facing-correct share and the facing-aware column reported |
| 9 | B_unmirrored stays selectable in the loop arms | confirmed | excluded from the final pool; test (fails before the fix) |
| 10 | R3 dev90 check is not independent of the calibration | confirmed | DEV_LOG R3 (4), LLM_DESIGN R3 corrected |
| 11 | R1 headline is fragile and sibling-driven | confirmed | rank tests, leave-top-k, CV threshold and the id-distance split added |
| 12 | DF-X counts a mirror decision twice and is facing-free | confirmed (5x, not 6x) | disclosed; secondary columns pair_facing / pair_mirror_nbr in n2s.fidelity; test |
| 13 | readability cost reported without paired tests | confirmed | paired tests next to every DF-X gain; a non-inferiority criterion pre-registered |
| 14 | percentile CIs over tied pairs read as significant | confirmed | sign and Wilcoxon p everywhere; significance rule |
| 15 | wrong statistic in R3 (2), net pick count | confirmed | 27.6% / 54.5% breaking shares, 21 / 2 gross pick changes |
| 16 | finding text claims a facing the evidence does not support | confirmed | weak relations ask for mirror images without a facing; clock-gate rates learned; test |

### Code fixes

**(2) The hold-out, extended to near duplicates.** `n2s.topo_sim.holdout_ids` returns the dev_confirm90 families
plus every dev pair (any reference kind) whose topology similarity to a dev_confirm90 pair is at least 0.99
(NEAR_DUPLICATE_SIM, the cut exemplars() applies). `train_prior.py --holdout` and `learn_conventions.py` both use it.
- 21 pairs join the 118 of the hold-out families (139 in all), all sim 1.0 to their query:
  - ag-1446: ag-1364, 1400, 1403, 1413, 1416, 1424, 1438, 1440, 1448, 1449, 1456, 1460;
  - ag-1525: ag-1541, 1542;
  - ag-2533: ag-2519;
  - ag-3030 / ag-3036: ag-2737, 3013, 3042, 3044, 3062, 3068.
  The review named 11 of them.
- **Prior** (`models/r7/layout_prior_devholdout.pkl`, retrained): 2,563 -> 2,542 circuits. Val x / y accuracy
  0.704 / 0.787 -> 0.706 / 0.788; precision at p >= 0.7: x 0.853 -> 0.852, y 0.915 -> 0.914.
- **Conventions** (`learned_conventions.json`, regenerated with `--no-index`): 2,392 -> 2,371 pairs.
  - 241 rates move. The largest are converter_train_ltr (0.461 -> 0.389) and converter_train_ltr_step
    (0.520 -> 0.456); no request quotes either. Next is brief_function_type_ok@rf_lc +0.027; every other rate moves
    by 0.02 or less.
  - No rate crosses 0.70 (the R8 / FACING_MIN_RATE cut) or 0.85, and no qualifier crosses its 20-case minimum.
    converter_train_ltr_step crosses 0.5.
  - 4 keys are added for (16): sym_mirrored@gate_channel / gate_only, sym_inward@clock_gate, sym_mirrored@clock_gate.
- **House rules as rendered**: 8,536 -> 8,537 characters, rules sha f09c1aff7ad66030 -> caf21ea26fd8da5f.
  - Counts change: H1.2 601 -> 600 drawings, H1.4 13,109 -> 13,053 and 8,550 -> 8,493 pairs, H2.2 8,895 -> 8,875,
    H6.4 2,391 -> 2,370, H7.1 1,516 -> 1,515 and 2,036 -> 2,021, the footer 2392 -> 2371.
  - Rates change: H2.1 clocked pass switch 86% of 232 -> 85% of 220, H2.3 capacitors 67% -> 66%, H5.2 multi-stage
    feedback 37% -> 39%, H7.1 inputs left 61% -> 62%, H7.3 supply on top 67% -> 68%, H8.1 U quartile 0.4 -> 0.41
    and strip p90 2.58 -> 2.53.
  - Every model request changes with them, LLM-direct's included. Parity holds (the parity test passes). The R6 entry's
    figures are those of the earlier text.
- **HINT_PRECISION**, re-measured with the retrained prior (`analyze_r5 --part4`, `results/r7/r5_hints.json`):
  - dev_confirm90 v2 hints: 3,824 lines at 95.5% (x 93.5%, y 95.8%), against 3,831 at 95.5% before;
  - probe30: 97.3% (96.7%);
  - the five pairs with near duplicates: 126 / 127 = 99.2% (140 / 140 before); the other 85 pairs 95.4% (95.3%).
  - The quoted "95%" stands.
- Test `tests/round7/test_holdout.py`: no dev pair left in the training pool (any reference kind) has sim >= 0.99
  to a dev_confirm90 pair. The conventions' and the prior's metadata name the held-out pairs.

**(3) The matcher: names can no longer split a structure.** `n2s.transfer.match` now makes two assignments: the
named one, as before, and the name-free one, in which the structure alone sets the score and the names only break
ties in the coherence step. It keeps the one with the higher reference-free `coherence`, and the named one on a tie.
Coherence is the query's adjacencies kept, plus 2 x the query's own pairs kept. No DF-X and no official drawing
entered the choice; the DF-X figures below are evaluation only.
- **ar-4585 -> ar-3583.** The coherence is 6 for the named map and 9 for the name-free one, so the name-free map is
  kept: RC1 -> R1 and RC2 -> R2, each resistor on the branch of its own transistors. C is 0.592 -> 0.886.
- **The 90 dev_confirm90 transfers.** 21 take the name-free map, most of them below the gate. Inside the gate the
  map changes on 3 of 41 pairs: ag-1211 C +0.006 (with its label change), ag-1444 -0.016, ar-4585 +0.294.
- **Self-transfer with shuffled names** (the review's script, same seed):
  - flat circuits: 0 / 50 non-isomorphic maps (was 1 / 50);
  - block and hierarchical circuits: 1 / 25 (was 5 / 25). ag-1180 is left: its identical legs need a swap of
    several devices at once, which the pairwise coherence step cannot make.
- **Names reversed within each kind**, 200 small dev pairs: the old matcher gave a non-isomorphic map on i2n-2078,
  amsnet-422, amsnet-720 and amsnet-747; the new one gives one on none of them. ag-1180 still has 6 wrong devices.
- **Tests:**
  - the ar-4585 shape;
  - i2n-2078 with reversed names (the prototype is not an isomorphism, the new map is);
  - the named map is kept on a coherence tie.
- The module doc and the old test's claim ("a structural difference is never overridden") are corrected.

**(5) C wires the query's auto-named internal nets.** transfer_plan drops a mapped label net whose brief net class is
'internal', as transferred_grid did already, so the request text and C now agree.
- The filter removes 17 nets on 10 of the 41 gated pairs, exactly the review's list (ag-1211, ag-1223, ag-1694,
  ag-2455, ag-2456, ag-2460, ag-2484, ag-2533, ag-3257, ag-3352).
- Test: ag-2456 from ag-2455; n8, n10 and n11 are mapped but not labelled.

**C re-drawn after (3) and (5)** (runs/rfix/c_new; dev_confirm90; C at every similarity, gate applied here):
- The same C file as before on 29 of 41 gated pairs. All 41 are still gated and deliverable.
- On the 9 pairs with only label changes, C gains +0.006 to +0.016 each. Bends rise by 5-16 per drawing and
  crossings by 0-2, which is R4's trade-off on C.

| comparison (dev_confirm90, n=90; claude_pin = B' + R4 as drawn now, else B + R4, else the draft) | mean [95% CI] W/T/L | sign p | Wilcoxon p |
|---|---|---|---|
| C after - C before (gated rule) | +0.0042 [+0.0004, +0.0111] 11/78/1 | 0.006 | 0.027 |
| gated rule (C before, else B' + R4) - B' + R4 | +0.0284 [+0.0034, +0.0570] 21/50/19 | 0.88 | 0.128 |
| gated rule (C after, else B' + R4) - B' + R4 | +0.0326 [+0.0082, +0.0604] 22/50/18 | 0.64 | 0.055 |

Against the pipeline's present claude_pin (B' + R4) the copy's gain is smaller than R1's +0.034 against the old B. It
is not significant under the rule above, either before or after the fixes.

**(4) The C policy.** `drivers.C_POLICY = "learned"`. The knob `-copylearned` is replaced by `-copyprefer`, which
gives the loop arms the prefer_c policy. Both policies are still recorded in every run, and llm_draft+C /
llm_draft+C_learned are still derived. The numbers are R3's candidate sets scored as the pipeline scores them now
(A, B' + R4, C; w = 4, label-only on; analyze_review part r1b; the changed C re-scored with the prior and
conventions of 37e9a12a, so only C differs):

| set | C | prefer_c - llm_draft | learned - llm_draft | readability of the picks (crossings / bends): llm_draft, prefer_c, learned |
|---|---|---|---|---|
| probe30 pilot (with context) | before fixes | -0.0175 [-0.061, +0.030] 8/9/13, p 0.37 | -0.0011 3/24/3 | 0.93 / 13.8, 1.67 / 23.6, 1.33 / 17.9 |
| | after fixes | -0.0056 [-0.047, +0.040] 9/9/12, p 0.71 | +0.0001 3/24/3 | 0.93 / 13.8, 1.87 / 25.5, 1.47 / 19.2 |
| dev90 LLM-direct (no context) | before fixes | +0.0307 [+0.005, +0.060] 23/50/17, p 0.097 | -0.0006 3/82/5 | 1.08 / 17.1, 1.34 / 21.5, 1.03 / 17.8 |
| | after fixes | +0.0349 [+0.010, +0.063] 24/50/16, p 0.036 | -0.0004 3/82/5 | 1.08 / 17.1, 1.44 / 22.5, 1.07 / 18.1 |

- With context, prefer_c does not gain.
- The learned score picks C on 6 of 30 pilot pairs and 8 of 90 dev90 pairs, for no net change. Under the default,
  C is therefore close to inert.
- prefer_c gains only on the no-context drafts. Those carry the sibling effect of (11), and the gain costs bends
  (+5 per drawing).
- Choosing prefer_c for no-context arms only would be a rule fitted on these 90 pairs, so it was not made.
- The choice is pre-registered in EXPERIMENT_PROTOCOL and confirmed on val.

**(6) analyze7 refuses cross-version tables.**
- `cross_arm_problems` lists every arm whose code_version differs from the others', and every arm whose requests
  carried a different house-rule text. The rules sha is read from the record or its config: 'unrecorded' for a model
  record from before the field, 'none' under -norules, which counts as a knob and not a mismatch.
- The run is refused unless `--allow-cross-version` is given. The table then names the mismatch.
- Example: `--arms llm_direct,draft_only` on the live dev records is refused, with code 70299bc6b3b8+dirty against
  b0577d19f932 and rules d8366a9d0b6ac366 against unrecorded.
- The headline comparison of draft arms against LLM-direct needs a fresh LLM-direct run at the draft arms' commit
  (protocol).

**(9) B_unmirrored is never a final candidate.**
- `select_version` / `select_policy` take `exclude`. run_draft passes the version B' replaced, and the record's
  final_selection lists it.
- Test: with B_unmirrored given the best score, the loop selected it before the fix (assert 1 != 1 failed) and does
  not after.

**(12) DF-X and mirror decisions** (official dev90 drawings, analyze_review part dfx; 58 drawings with mirror pairs,
mean 22.2 oriented devices and 15.4 reference pairs). Each flip is in place, against the untouched official drawing:

| flip | DF-X | orient_inv | pair_recall | pair_facing |
|---|---|---|---|---|
| one device of a reference neighbour pair | -0.056 | -0.062 | -0.299 | -0.340 |
| both devices (still mirror images, facing reversed) | -0.044 | -0.117 | -0.136 | -0.379 |
| a transistor in no reference pair (40 drawings) | -0.011 | -0.052 | 0 | 0 |

- Breaking a reference pair costs 5.0 times a lone flip. Reversing a pair's facing costs DF-X less than breaking it,
  although the drawing is then wrong on both devices.
- n2s.fidelity now reports two secondary columns, which are not DF-X terms (the frozen v2 endpoint is unchanged):
  - `pair_mirror_nbr`: over the reference's neighbour mirror pairs (no transistor of the kind between them in the
    row), the share the candidate draws as mirror images;
  - `pair_facing`: the share it draws with the reference's facing (inward / outward).
  Both come with `n_pairs_nbr_ref`. Test: a candidate with both pairs of the 5T OTA mirrored the other way has
  pair_recall 1.0 and pair_facing 0.0.
- **The drafts' same-side mirror findings applied in place** (LLM-direct dev90 drafts, 140 findings on 34 pairs; the
  means are over those 34):

  | | DF-X | pair_facing |
  |---|---|---|
  | base | 0.5679 | 0.401 |
  | the rule's facing | 0.5895 | 0.543 |
  | the opposite facing | 0.5871 | 0.461 |
  | rule - opposite | +0.0025 [-0.0034, +0.0088] 12/7/15, Wilcoxon p 0.90 | +0.082 [+0.002, +0.161] 18/7/8, Wilcoxon p 0.057 |

  Over 90 pairs this is the review's +0.0009. DF-X cannot tell the two facings apart. The facing-aware column
  favours the rule's facing, but not significantly. No DF-X gain is evidence for a facing rate.

**(16) The mirror finding's wording.**
- arrangecheck claims a facing only where the dev-wide rate of that facing is at least FACING_MIN_RATE (0.70, as
  R8). The rates:
  - gate+channel 72% (2,188), cross-coupled 91% (98) and shared channel outward 72% (1,296) keep their facing;
  - gate only 56% (748) and one clock gate 29% (34; new key) are weak.
- A weak pair drawn on one side is asked to become mirror images, by flipping either device:
  > M1 and M2 share gate net NB and stand side by side in row 0, both gates left; designers draw such a pair as
  > mirror images (80% of 748 dev cases), facing either way (gates facing each other in 56% of 748): flip M1
  > (orient M1 gate R) or flip M2 (orient M2 gate R).
- A weak pair already mirrored the other way is told the facing is optional.
- The finding list, B' and the selection term are unchanged; only the message changed.
- The live mechanism is measured separately for mirroring and for facing (protocol).

### Statistics and corrections

**(1) / (10) W_ARRANGEMENT = 4: the check outside the calibration set** (analyze_review part r3; LLM-direct's dev90
candidate sets; w = 4 with label-only on, against the score before R3). The weight was chosen against the official
drawings of the 30 probe pairs, which are part of the dev90 check.

| set | A / B | A / B / C | picks changed (A / B) |
|---|---|---|---|
| dev90, all 90 | +0.0057 [+0.0021, +0.0101] 16/70/4, sign p 0.012, Wilcoxon p 0.005 | +0.0064 [+0.0014, +0.0123] 14/69/7, p 0.19 / 0.038 | 21 A -> B', 2 B' -> A |
| the 30 probe pairs (calibration drawings) | +0.0130 [+0.0037, +0.0245] 8/21/1, p 0.039 / 0.008 | +0.0055 4/22/4, p 1 / 0.55 | 9 A -> B' |
| **the 60 other pairs (the check)** | **+0.0020 [-0.0008, +0.0055] 8/49/3, p 0.23 / 0.32** | **+0.0069 [+0.0012, +0.0140] 10/47/3, p 0.092 / 0.068** | 12 A -> B', 2 B' -> A |
| pilot sets (the calibration itself) | +0.0098 [+0.0021, +0.0195] 5/25/0, p 0.0625 / 0.0625 | +0.0023 5/23/2, p 0.45 / 0.47 | 5 A -> B' |

- **The label-only term, apart:**
  - A / B: +0.0076 on the probe30 subset and +0.0025 over dev90, from ag-2460 and i2n-1347 alone (both probe30, 2/0,
    p 0.5);
  - A / B / C: +0.0044 on probe30, from i2n-1347 alone (1/0);
  - on the 60 other pairs it changes no pick, so the 60-pair figure is the arrangement term alone.
- **Leave-one-out on the pilot** (A / B, label-only on, grid 0-32): w is chosen on 29 pairs and applied to the 30th.
  The fold choices are 32 (29 times) and 16 (once), never 4.
- **Reading:**
  - Out of calibration, the A / B gain is not significant.
  - The A / B / C gain on the 60 is +0.0069, with Wilcoxon p 0.068: not significant either.
  - The pilot's +0.0098 is in-sample, with exact p 0.0625 (5 W / 0 L).
  - Any later probe30 live number for this weight is in-sample too.
  - The weight stays at 4 (it is the shipped default), recorded as dev-tuned. It is confirmed on val with a
    pre-registered w (protocol).
- **The selection term is partly circular.** B' is built to zero the mirror share that the term rewards, so a
  selection pick of B' is not independent evidence for the mirror rule.
- **The readability of the picks** (dev90 A / B):
  - crossings 0.50 -> 1.08, +0.58 [+0.20, +1.07] 12/78/0, Wilcoxon p 0.0005;
  - bends 12.6 -> 17.1, +4.51 [+2.09, +7.73] 22/67/1, p 0.0001;
  - on the 60 other pairs: crossings +0.15 (6/0, p 0.031), bends +2.20 (13/1, p 0.006).

**(11) R1, the gated copy, against claude_pin as R1 measured it** (analyze_review part r1; results/r7/r1_exemplar_c.json;
C at every similarity from runs/r1/c_offline)

| | mean [95% CI] W/T/L | sign p | Wilcoxon p |
|---|---|---|---|
| gated rule - claude_pin, 90 pairs | +0.0345 [+0.0093, +0.0631] 22/50/18 | 0.64 | 0.064 |
| without the top 1 pair (ar-2010, exemplar ar-2009, +0.705: 23% of the total) | +0.0269 [+0.0051, +0.0521] | 0.75 | 0.10 |
| without the top 3 | +0.0173 [-0.0008, +0.0384] | 1 | 0.24 |
| without the top 5 | +0.0087 [-0.0080, +0.0255] | 1 | 0.49 |
| probe30 pairs | +0.0120 [-0.0318, +0.0661] 8/9/13 | 0.38 | 0.92 |
| the other 60 | +0.0457 [+0.0168, +0.0834] 14/41/5 | 0.064 | 0.007 |
| without the analoggenie -> analoggenie C pairs | -0.0004 [-0.0211, +0.0314] 4/50/9 | 0.27 | 0.27 |
| queries not from AnalogGenie | -0.0005 4/35/9 | 0.27 | 0.27 |

- **Concentration.** Nine pairs carry all of the gain. The top five are ar-2010 (+0.705), ag-3036 (+0.449),
  ag-1446 (+0.445), ag-2526 (+0.398) and ag-3030 (+0.369).
- **The threshold.**
  - In-sample by threshold: 0.5 +0.026, 0.55 +0.030, 0.6 +0.035, 0.65 +0.027, 0.7 +0.025.
  - Choosing it by 2-fold cross-validation (1000 random halves, tuned on one half, applied to the other) gives a mean
    of +0.0277 (5-95%: +0.0175 to +0.0345); the folds choose 0.6 in 64%.
  - Leave-one-out chooses 0.6 every time.
  - So 0.6 is in-sample, and the honest estimate is about +0.028. EX_MIN_SIM = 0.6 (R5 (b)) inherits the same
    in-sample choice.
- **C - claude_pin by the id distance of query and exemplar** (41 C pairs):

  | id distance | n | C - claude_pin | sign p / Wilcoxon p |
  |---|---|---|---|
  | <= 5 (same source batch, e.g. ag-1546 / 1547, ag-2526 / 2527, ar-2010 / 2009) | 16 | +0.120 [+0.033, +0.225] 10/0/6 | 0.45 / 0.044 |
  | 6-100 | 14 | +0.086 [+0.020, +0.164] 9/0/5 | 0.42 / 0.068 |
  | > 100 or another source | 11 | -0.002 [-0.110, +0.133] 3/1/7 | 0.34 / 0.49 |

- **Siblings.** No exemplar is in its query's family, and all 41 are dev and exact. Five exemplars are themselves
  dev90 queries: ag-1047, ag-1077, ag-2455, ag-2456 and ag-3352.
- **Reading.** The gain is AnalogGenie sibling retrieval: the exemplars whose ids neighbour the query's, from the same
  source batch but in another exact-topology family. It is not convention transfer in general, and exemplars far
  from the query gain nothing. The family split (exact topology hash) does not separate such siblings.
- After the fixes, against B' + R4, the closest bin (<= 5) is +0.099 (9 W / 7 L, p 0.074) and the farthest is
  +0.025 (4/6, p 0.63).
- For val, the C gain is reported split by sibling status (protocol), so that exemplar transfer is not credited with
  what the split leaves as near-duplicate siblings.

**(13) Readability, paired, beside each LLM-free DF-X gain** (analyze_review part r2; deliverable versions of
runs/r2, n = 88 dev90 / 30 probe30; complex in brackets). The official dev90 drawings average 1.80 crossings and 11.2
bends (complex 18.9).

| change (dev90) | DF-X | crossings | bends | util |
|---|---|---|---|---|
| B -> B' | +0.0069 [+0.0029, +0.0117] 23/8, p 0.005 | +0.20 [+0.02, +0.42] 8/2, p 0.080 | +0.77 [-0.17, +1.99], p 0.36 | -0.0002, p 0.70 |
| B -> B + R4 | +0.0038 [+0.0017, +0.0063] 16/2, p 0.002 | +0.42 [+0.14, +0.81] 10/0, p 0.002 | +4.16 [+1.84, +7.61] 20/0, p 0.0001 | 0 |
| B -> B' + R4 | +0.0105 [+0.0053, +0.0165] 29/6, p 0.0001 | +0.75 [+0.30, +1.30] 16/2, p 0.0015 (complex 1.14 -> 3.17) | +4.12 [+1.66, +7.66] 22/7, p 0.0005 (complex 24.7 -> 37.0) | -0.0002, p 0.70 |
| A -> B' + R4 | +0.0210 [+0.0132, +0.0294] 49/11 | +1.23 [+0.67, +1.88] 33/4 | +11.4 [+8.0, +15.4] 77/9 | -0.098 [-0.112, -0.083] 5/83 |
| B' + R4 -> C (41 C pairs) | +0.062 [+0.009, +0.125] 21/19, p 0.13 | +0.37 [-0.59, +1.12] 15/4, p 0.057 | +5.4 [+1.7, +9.0] 27/10, p 0.0008 | -0.014 [-0.023, -0.004], p 0.012 |
| W_ARRANGEMENT 4: picks, A / B | +0.0057 (above) | +0.58 [+0.20, +1.07] 12/0, p 0.0005 | +4.51 [+2.09, +7.73] 22/1, p 0.0001 | |
| probe30: B -> B' + R4 | +0.0124 [+0.0002, +0.0256] 10/4, p 0.068 (n.s.) | +1.20 [+0.40, +2.17] 10/1, p 0.004 | +5.7 [+2.1, +10.1] 11/3, p 0.007 | 0.0002 |

- **R4, not B', carries the cost of B' + R4.** B' alone adds 0.20 crossings (p 0.080) and 0.8 bends (n.s.). Wiring
  the internal nets adds 0.42 crossings and 4.2 bends, both significant.
- **Against the official drawings.**
  - Bends: every B variant is above the official level (17.6-21.8 against 11.2).
  - Crossings: they stay below it only on average. On complex pairs B' + R4 has 3.17 against 3.27.
  - The earlier sentence "crossings stay at or below the official level" hid the bends; it is corrected in R2.
- **Util.** Every B variant has half the draft's util (0.083 against 0.18), and C has 0.070.
- Each of C, B', R4 and W_ARRANGEMENT gains DF-X with a significant readability loss. The non-inferiority criterion
  pre-registered in the protocol fails for every one of them on dev, which is a decision for the lead.

**(14) Bootstrap CIs over mostly tied pairs.** These earlier claims do not meet the rule (at least 6 differing pairs
and Wilcoxon p < 0.05):

| claim | as reported | under the rule |
|---|---|---|
| R3 pilot w = 4 | +0.0098 [+0.0021, +0.0196] 5/25/0 | 5 pairs differ, p 0.0625: not significant |
| R2 pilot B' + R4 - B | +0.0124 [+0.0009, +0.0252] 10/16/4 | Wilcoxon p 0.068, sign p 0.18: not significant |
| R3 label-only term | +0.0025 [+0.0000, +0.0065] 2/88/0 | 2 pairs: not significant |
| R1 gated rule | +0.034 [+0.009, +0.063] 22/50/18 | Wilcoxon p 0.064, sign p 0.64: not significant |
| R3 dev90 A / B / C at w = 4 | +0.0064 [+0.0014, +0.0123] 14/69/7 | Wilcoxon p 0.038, sign p 0.19: significant by the rule, not by the sign test |

Still significant under the rule: B' + R4 - B on dev90 (p 0.0001), R4 alone (p 0.002), B' alone (p 0.005), the R3
dev90 A / B check over all 90 (p 0.005, but see (10)), the R5 part 1 knob effects of -nobrief (+0.034 19/5/6,
Wilcoxon p 0.010) and -norules (-0.037 8/4/18, p 0.019; sign p 0.076). -noex (-0.032 10/3/17, p 0.18) is not.

**(15) R3 (2), corrected.**
- With the conflicts counted (pairs that break the rule but cannot be flipped), the rule breaks:
  - 27.6% of the official ruled pairs (58 findings + 52 conflicts of 398);
  - 54.5% of Claude's (170 + 59 of 420).
- 14.6% and 40.5% are the shares flagged as fixable findings.
- At w = 4 the dev90 A / B picks change on 23 pairs: 21 A -> B' and 2 B' -> A. 19 was the net count.

**(8) The facing of B''s flips** (R2's findings on B, judged against the official drawing; dev90):
- Of the 170 flagged pairs, the official draws 102 as mirror images. 72 of those (71%) face as the rule asks, which
  is 53% of the 136 pairs the official draws as one row pair.
- By relation, among the official's mirror images:
  - gate+channel 38 / 51 (75%);
  - shared channel 25 / 33 (76%);
  - gate only 9 / 18 (50%).
- With the facing-aware column, B -> B' + R4 moves:
  - pair_mirror_nbr 0.663 -> 0.788 (+0.125, 23/0);
  - pair_facing 0.553 -> 0.656 (+0.103 [+0.054, +0.156], 21/4, p 0.0003);
  - pilot: pair_facing +0.152, p 0.004.
- So about four fifths of B''s mirroring gain on the official's neighbour pairs comes with the official's facing. The
  gain is not only DF-X's reward for mirroring, but the weak relations contribute mirroring alone.
- B' was not limited to the strong relations: that would be a rule tuned on these flips. It is a decision for the
  lead, with val confirmation.

**(7) R5 part 5, corrected.** `draft_only-briefv1-hintsv1-exv1` reproduces the b0577d19 request except for the house
rules.
- R6 rewrote them: rules sha d8366a9d0b6ac366 at b0577d19, f09c1aff7ad66030 at R6, caf21ea26fd8da5f now.
- A replay at HEAD missed the cache on ag-1077, ag-1446 and ag-1211, and its request differs from the saved one in 46
  lines, all in the house-rules section.
- No -rulesv1 knob was added: no planned run needs the version-1 request (the protocol asks for every arm to be re-run
  at one commit).

### What was not re-run
- R3's candidate-set scores (prior_ll, prior_conflict), R1 (b)'s pilot scores and every R5 / R6 number were computed
  with the hold-out prior and conventions before (2). They were not re-run. The prior differs by 21 of 2,563
  training circuits.
- The re-measured hint precision (above) is the only prior-dependent number checked: it is unchanged at 95.5%.
- Nothing here was run live. The val confirmations and the readability criterion are pre-registered in
  EXPERIMENT_PROTOCOL ("Dev-tuned constants and pre-registered choices").

## 2026-11-18: merge of r7-llm

r7-llm (567e44be) merged into the dev branch at 21070f13 (r7-kblocks, r7-eesch, f42dfe53). Two commits: the merge
(73726711; conflict resolutions only, 615 passed, 1 xfailed) and a follow-up with the semantic carry-overs. Offline;
no model calls. Section numbering: r7-llm's LLM_DESIGN section 7 (the R0 entry above cites it) is section 11 here.
LLM_DESIGN section 12 describes the prompts after the merge.

**Conflicts** (7 files), resolved keeping both sides' behaviour:
- llm_direct7.py: r7-kblocks' coupling note, role blocks, `symbol_table(circuit)` and mechanics sha, beside r7-llm's
  label-only repair.
- prompts.py: both sides' additions kept.
- drivers.run_draft: r7-llm's hint and exemplar versions, called with r7-kblocks' `symbol_table(s.circuit)`.
- analyze7.py: every flag and table of all sides. Flags: --dfx, --allow-cross-version, --allow-mixed (with the
  mechanics refusal). Tables: coupling completions, hierarchy, device scope, scored devices and cost. The truncation
  message is kept.
- test_studio_draft.py: both sides' tests kept.
- DEV_LOG and LLM_DESIGN: every section of both sides is kept.

**Semantic carry-overs** (follow-up commit):
1. *Brief version 2 carries the K facts.* brief2 builds on `brief_data`, so r7-kblocks' facts reach it:
   - cell windings, with the coefficient resolved per instance (brief2.py:242-243, from brief.py:437 / 382-406);
   - top-level windings (brief2.py:249-250, from brief.py:450);
   - transformer structures (brief2.py:133, from brief.py:789).
   Checked on all 26 dev pairs with K cards. Each of the 45 coupling lines of the version-1 brief is in version 2
   word for word, and version 2 has no other coupling lines. The ct_inductor decks (ag-1103, ag-1114, ...) read "L1
   and L2 not magnetically coupled: K12 k={k} = 0 in the definition and in every instance (...)".
   Hash seed: brief 1, brief 2, the mechanics sha and the whole default draft_only request were built offline with
   PYTHONHASHSEED=0 and =1 (the real driver, a scripted client, the dev hold-out prior). All 104 files are
   identical. The requests carry house rules, brief and hints on 22 pairs and house rules and brief on 4 (no K pair
   has an exemplar of similarity >= 0.6). tests/round7/test_merge_llm.py repeats the seed check on 5 pairs,
   including ag-1446, which has an exemplar section.
2. *Symbol table in the offline request builders.* r7-llm's builders now use `symbol_table(s.circuit)`, as
   run_draft does (analyze_r5.py:570, analyze_r6.py:238-240). The check against b0577d19's saved requests compares
   with the symbol table those requests carried (analyze_r5.py:590).
3. *Tool description.* The brief tool's description in `tools.TOOL_DOCS` now describes brief version 2 (tools.py:156).
   It lists no devices and names the K windings, transformers and drawn rates. SKILL.md was regenerated with
   `python -m n2s.studio skill --write`; the equality test passes.
4. *learned_conventions.json.* No merged branch adds convention keys: r7-kblocks and r7-eesch do not touch
   learn_conventions.py. The file was regenerated anyway with r7-llm's flags (--no-index, extended hold-out).
   - The 224 rate keys are the same set as before. One rate moves: structure_no_intruder, because r7-kblocks'
     transformer structures now count. n goes from 6,083 to 6,095 and k from 5,004 to 5,014; the rate stays 0.8226.
     By dataset, analoggenie goes from 0.7984 to 0.7983 and image2net from 0.818 to 0.8191.
   - Everything else is equal: categorical, labels, port sides, distributions, and meta (2,371 pairs, 128 held out).
   - The house rules are unchanged (8,537 characters, rules sha caf21ea26fd8da5f).
   - The file is committed regenerated, so it is the script's output at this tree.
   - The exemplar index (not regenerated by r7-llm either) has the merged-tree signature for all 26 K pairs.
5. *mechanics_sha.* r7-kblocks' sha covered the symbol table and the attributes only. It missed r7-llm's shared
   label-only repair round: a pre-r7-llm LLM-direct record would pass the per-pair check against a post-merge draft
   arm.
   - The sha now hashes `llm_direct7.mechanics_text` (llm_direct7.py:157-174): system prompt, symbol table,
     attributes, file format and the four repair messages.
   - The repair templates are llm_direct7 constants (llm_direct7.py:60-63). run() uses them (lines 277-301), and
     prompts.py imports the same objects (prompts.py:221-223).
   - LLM-direct's first request equals the draft arm's without context, byte for byte (parity test on ar-4369, ag-1103
     and ag-1122). The label-only repair message is also equal in both arms (r7-llm's test).
   - New values (old -> new): ar-4369 bd46c4bb61e14335 -> 5d4cdc0470b582c3; ag-1103 2726196dc8462c83 ->
     0bd9d98e760aaee2; ag-1122 e444e43f7fc60cf6 -> e9df81eb94040913.
   - Records made before this commit are refused against records made after. No usable record is lost, because the
     dev LLM-direct records predate the field.
6. *analyze7 and EEschematic.* r7-llm's house-rule check counted EEschematic records (model calls, no rules_sha) as
   'unrecorded', which would refuse every table that has the EEschematic arm beside a rules-carrying arm.
   EEschematic's prompts carry no house rules, so harness run_eesch is now left out of that check
   (analyze7.py:114-121). The code-version check is unchanged. The EEschematic dev run is pinned at 21070f13, so a
   table beside arms run at this commit needs --allow-cross-version (decision for the lead).

Tests: tests/round7 614 passed, 1 xfailed (10 new in test_merge_llm.py); tests/test_eeschematic_offline.py 11 passed.

## 2026-11-18: DF-X version 2 amended: vccs / vcvs control pins dropped like a switch's (offline, no model calls)

This closes the open question of the R0 entry. It is a metric change made from dev data only, before any val or
test read. The endpoint text is in EXPERIMENT_PROTOCOL.md (Endpoints, item 1) and the design in LLM_DESIGN.md
section 11 (R0).

**The claim, checked on dev only** (the reference.json of the 2,681 dev pairs; no val or test file was opened):

| kind | dev official instances (pairs) | drawn with 2 pins | other |
|---|---|---|---|
| vccs | 164 (114) | 164 | - |
| vcvs | 13 (13) | 12 | 1 with 4 pins: lt_schmitt_trigger_bjts_2 (LTspice) |
| switch (for comparison) | 232 (40) | 230 | 2 with 3 pins (p, n, ctrl) |
| cccs / ccvs | 0 / 1 | - / 1 | 2-pin kinds in our netlist (`netlist.py`: no control pins) |

It holds: 176 of 177 dev official vccs / vcvs have 2 pins, while our n2s_vccs / n2s_vcvs symbols have 4 (p n cp cn).

**Change:**
- `fidelity.CONTROL_PINS` now has three entries: switch, vccs and vcvs, each `("cp", "cn")`. Version 1 is unchanged.
  Under version 2, flipping only a source's control pins no longer counts as an orientation change. Flipping its
  output pins still does.
- The one 4-pin official vcvs had no descriptor under version 1, so it was left out of the orientation terms. Under
  version 2 it is compared by its output branch. None of the re-scored records covers that pair.
- Every version-2 score now names its definition: `dfx_control_kinds` (from `fidelity.version_fields`).
  `analyze7.py --dfx 2` refuses a version-2 record that lacks the field (scored when only the switch was in it) or
  has other kinds (`DFX_CONTROL_KINDS`). Such records are re-scored with `rescore_dfx.py`. Reason: the re-score
  keeps a record's code_version, so the code-version check alone would not keep the two definitions apart.
- `rescore_dfx.py` records `controlled_source_devices` and `dfx_control_kinds`, and attributes an orientation shift
  to `controlled_source` as well as to `switch`.
- Tests:
  - test_fidelity: vccs and vcvs. A control-pin flip scores as unflipped under version 2 and is unchanged under
    version 1. An output flip counts. 4-pin against 4-pin, and the marker fields, are covered.
  - orient_view drops pins for switch / vccs / vcvs only; cccs / ccvs are untouched.
  - test_dfx_rescore: the analyzer refuses earlier-definition records and reads them under --dfx 1; the re-score
    attributes the shift to the source.
  - The new tests fail with the switch-only `CONTROL_PINS`.

**Re-score (offline, read-only on runs/r7):**
`scripts/r7/rescore_dfx.py --split dev --src runs/r7 --arms <the 16 below> --jobs 2`
- It was run twice into scratch (not in place, not committed): once at d49e38a9 (switch only, "before") and once
  at this commit ("after").
- Arms: every runs/r7/dev/*.jsonl except the ledgers and eeschematic* (the live run): 540 records.
- Version 1 is reproduced on 540 of 540 records in both runs and is identical between them.
- The "before" run equals the R0 entry's numbers (for example LLM-direct 0.622 -> 0.634).

| arm | n | DF-X_all v1 | v2 before | v2 after | after - before | pairs that moved (v2) |
|---|---|---|---|---|---|---|
| llm_direct (dev_confirm90) | 90 | 0.6218 | 0.6342 | 0.6347 | +0.0005 | ar-10 (vccs) 0.575 -> 0.591; ar-3941 (vcvs) 0.972 -> 1.000 |
| draft_only | 30 | 0.6467 | 0.6653 | 0.6662 | +0.0009 | ar-3941 0.972 -> 1.000 |
| draft_only-nobrief | 30 | 0.6808 | 0.6990 | 0.6999 | +0.0009 | ar-3941 0.972 -> 1.000 |
| draft_only-noex | 30 | 0.6154 | 0.6335 | 0.6345 | +0.0009 | ar-3941 0.439 -> 0.467 |
| draft_only-noprior | 30 | 0.6439 | 0.6619 | 0.6628 | +0.0009 | ar-3941 0.972 -> 1.000 |
| draft_only-norules | 30 | 0.6134 | 0.6287 | 0.6296 | +0.0009 | ar-3941 0.972 -> 1.000 |
| draft_only@llm_draft_loop (A) | 30 | 0.6467 | 0.6653 | 0.6662 | +0.0009 | ar-3941 0.972 -> 1.000 |
| draft_plan_only@llm_draft_loop (B) | 30 | 0.6549 | 0.6804 | 0.6813 | +0.0009 | ar-3941 0.972 -> 1.000 |
| llm_draft@llm_draft_loop | 30 | 0.6456 | 0.6675 | 0.6684 | +0.0009 | ar-3941 0.972 -> 1.000 |
| llm_draft_loop | 30 | 0.6445 | 0.6664 | 0.6673 | +0.0009 | ar-3941 0.972 -> 1.000 |
| rules | 30 | 0.5076 | 0.5246 | 0.5255 | +0.0009 | ar-3941 0.626 -> 0.654 |
| prior | 30 | 0.5924 | 0.6100 | 0.6110 | +0.0009 | ar-3941 0.584 -> 0.611 |
| oracle | 30 | 0.7323 | 0.7566 | 0.7575 | +0.0009 | ar-3941 0.630 -> 0.658 |
| elk | 30 | 0.2073 | 0.2148 | 0.2157 | +0.0009 | ar-3941 0.245 -> 0.273 |
| vb_planner | 30 | 0.2589 | 0.2669 | 0.2678 | +0.0009 | ar-3941 0.417 -> 0.444 |
| ac_shelf | 30 | 0.2368 | 0.2434 | 0.2443 | +0.0009 | ar-3941 0.273 -> 0.301 |

Reading:
1. **Which pairs.** Only two pairs of these records have a controlled source: ar-10 (one vccs, G1) and ar-3941 (one
   vcvs, E1), both drawn with 2 pins officially. Every arm draws the source's output branch as the official drawing
   does, so in every record the device goes from never agreeing to agreeing.
   - ar-3941: orient_inv +1/6 over 6 terms, i.e. DF-X +1/36 = +0.0278 in each of the 16 arms.
   - ar-10: +1/10 over 6 terms, i.e. +1/60 = +0.0167 (LLM-direct only; ar-10 is not in probe30).
   - No pair goes down. Each arm is now +0.008 (ac_shelf) to +0.026 (B) above version 1.
2. **Paired comparisons.** No paired difference between the probe30 arms moves, because each arm gains exactly
   +1/36 on the same pair. For example:
   - B - LLM-direct: +0.036 [+0.005, +0.069], 18/4/8, before and after.
   - draft_only-norules - draft_only: -0.037 [-0.066, -0.008], 8/4/18, before and after.
   - The o2 regret of llm_draft (0.0144) and llm_draft_loop (0.0162) is unchanged, and no best candidate changes.
   On dev_confirm90, a paired difference between two arms can move by at most (1/60 + 1/36) / 90 = 0.0005: the two
   pairs' orientation term, and only if one arm agrees there and the other does not.
3. **Twin ceiling.** It stays at 0.801: no matched dev twin has a vccs or vcvs on either side.
   **Metric sanity** (validate_metrics' 300 dev pairs):
   - self, mirror, content-free and random are built from the reference's own 2-pin devices, so they do not move.
   - VB planner and AC shelf move on the 13 pairs with a vccs or vcvs (12 up, ar-3553 unchanged): +0.0014 each over
     the 300.
   - results/r7/metric_validation.json was not regenerated. Its version-2 VB planner / AC shelf means are 0.0014
     low; every other number in it is unchanged.
4. **Committed results under the switch-only definition** were left as written. They include
   results/r7/dfx_v2_rescore.json and the r7-llm offline summaries (review_fixes.json, r1_exemplar_c.json, ...). By
   readings 1 and 2, their probe30 paired numbers are unchanged, and their dev_confirm90 paired numbers can be off
   by at most 0.0005. Version-2 records written before this commit (r7-llm's local runs/r*/ trees) are refused by
   `analyze7.py --dfx 2` until re-scored.
5. **Not changed:** the 2 official switches drawn with a third pin (p, n, ctrl). Under version 2 our 4-pin switch is
   seen as (p, n), but those references have no descriptor, so the device stays out of the orientation term as in
   version 1. No scored record has such a pair.

Tests: tests/round7 618 passed, 1 xfailed (4 new: test_fidelity 3, test_dfx_rescore 1).

## 2026-11-18: merge review of r7-llm (17 findings; offline, no model calls)

Independent reviewers checked the merged dev branch at 7ab78899. Each finding was reproduced first: offline, in
scratch, with a read-only copy of the replay cache where a replay was needed. Code fixes: 3b3a2af0; documents
(EXPERIMENT_PROTOCOL, BASELINES, LLM_DESIGN, this entry): the commit after it. The live EEschematic run (worktree
n2s_run, pinned at 21070f13) and the readability workflow (n2s_read) were not touched.

| # | finding | verdict | fix |
|---|---|---|---|
| 1 (high) | role-block geometry registry process-wide: a pair staged in another thread replaced it mid-stage | reproduced | per-thread ContextVar |
| 2 | brief v2 named a K winding as a converter's power-train inductor | reproduced (i2n-1012, i2n-1197) | windings skipped; converter keys re-learned |
| 3 | EEschematic wire_correct prompt lists a set in hash order | reproduced (ag-1077, ag-1211) | set sorted; seed recorded; docs |
| 4 | matched controls take a stale / infra-failed source count; --resume keeps them | reproduced | usable source only, named; resume and analyze7 check it |
| 5 | no guard on the learned prior | reproduced (code) | dev refuses another prior; analyze7 checks prior_sha |
| 6 | no-draft ablation showed version-1 exemplars | reproduced (code; test) | version-2 section; versions recorded |
| 7 | o2 of the loop arms counted B_unmirrored | reproduced (code) | excluded versions left out, named |
| 8 | rescore_dfx checked a v2 record's v1 against its v2 DF_X | reproduced (test) | own v1 compared; o2.v1 recomputed |
| 9 | run_direct: one label for every rules variant, sha of '', no cache / out-root flags | reproduced (code) | labels, None sha, --out-root / --cache-dir / --cache-mode |
| 10 | run7 --resume skipped every recorded pair; no dirty refusal, no harness | reproduced (code; test) | resume rule of the other harnesses, --allow-dirty, harness run7 |
| 11 | derived draft_only@ / draft_plan_only@ inherited the loop's C and mirror config | reproduced (test) | DERIVED_CONFIG overrides |
| 12 | documented EEschematic table command refused after the merge | reproduced | BASELINES.md commands |
| 13 | no sign test, no Holm in analyze7 | confirmed | sign p, Holm per family (--family) |
| 14 | protocol's selection score listed 4 of 6 terms | confirmed | protocol |
| 15 | hint precision quoted is measured on the evaluation pairs | confirmed | protocol exception, comment, out-of-sample figure |
| 16 | a dev evaluation pair's exemplars could be other evaluation pairs | reproduced (5 of 90) | held-out pool excluded for held-out queries |
| 17 | protocol's ablation list lacks the merged components; decision not recorded | confirmed | list extended; decision slot, pending |

**(1) Role-block geometry per thread** (src/n2s/io/xschem.py, session.py, ops.py, xschem_hier.py).
- Reproduced deterministically. Draft DECK2 had X3 at rot 2, and another thread called `use_role_blocks(None)`
  inside write_design's cell drawing. The result was GeometryMismatch "ota: instances X1 (ota.sym, 80x80) and X3
  (ota.sym, 80x80) ...". Alone, the same draft is deliverable.
- The reviewer's concurrent race (ag-1103 draft, ar-4369 engine versions in a second thread) gave 0 of 6 before the
  fix and 2 of 2 after (6 and 14 flat versions were staged meanwhile).
- Fix: `_ROLE_GEOM` is a `contextvars.ContextVar` (per thread). `using_role_blocks(blocks)` sets and restores it.
  `Session.stage` wraps the whole stage in it, and so does `ops.restage_error`'s probe.
- write_design also writes the cell symbols from its own objects. `<model>.sym` no longer goes through the shared
  `_BLOCKS` dict, where a same-named cell of another deck could replace it between creation and writing.
- Tests (test_role_blocks): a stage with another session staging a flat deck inside write_design is deliverable,
  and its cell symbol equals the shipped role block (fails before the fix with the error above); the registry is
  per thread and restored.

**(2) Converter hypothesis vs K windings** (brief2.converter_trains).
- Brief v2 named L1 (i2n-1012, an oscillator) and LP1 (i2n-1197) as power-train inductors, "lying horizontal in
  90%", beside the K facts' transformer. The official windings are vertical.
- Fix: inductors named in the circuit's K cards (resolved case-insensitively) are skipped.
- `learn_conventions.py --no-index` re-run. Only the four converter keys move: converter_hyp_type_ok 73 / 85 ->
  72 / 83 (0.859 -> 0.868), converter_inductor_horizontal 81 / 90 -> 81 / 88 (0.900 -> 0.921), converter_train_ltr
  and _step by 2 / 4. The brief now quotes 87% / 92%. House rules unchanged (8,537 characters, sha
  caf21ea26fd8da5f).
- Tests: test_merge_llm (both pairs: the transformer is stated, no converter hypothesis), test_conventions_r9 (a buck
  whose inductor is a winding).

**(3) EEschematic prompts and the hash seed** (eeschematic.py, run_eesch.py, BASELINES.md, protocol).
- Audit: a client fed the live run's replies by call index (read-only cache copy, the live ledger order) and the
  fingerprint of every prompt was recorded.
  - At 7ab78899, ag-1077 under seed 0 differs from the live run at 5 of 115 calls, from call index 6 on, all
    wire_correct, only in the set's order ("{'MXMc1', 'MXMc2'}" vs "{'MXMc2', 'MXMc1'}"). Under seed 4 all 115 are
    equal.
  - Fix: `_set_text` writes the same set literal, sorted.
  - After the fix, all 115 prompts of ag-1077 are identical under seeds 0-4, and all 150 of ag-1211 under seeds 0-1.
    Against the pinned live run, 5 / 115 and 9 / 150 prompts now differ, all wire_correct with 2+ devices.
- Records carry `python_hash_seed`. BASELINES.md now states the caveat for the live run: resume it with a fixed
  seed; its pairs are a sample under random seeds, and they do not replay in full at the fixed commit either.
- Test (test_eeschematic7): the scripted notebook OTA run gives the same request fingerprints under three seeds, and
  the overlap text is sorted (fails before the fix).

**(4) Matched controls** (run_studio, analyze7).
- `source_record` accepts the source arm's last record of the pair only at the run's code_version and without
  infra_error, error or refusal; otherwise the control is refused with the reason. Before, the infra-failed loop
  record's n_candidates 1 gave prior_bon1.
- The control records `matched_source` {arm, code_version, record key, count}. The record key hashes the fields a
  re-run changes (code_version, sha, time, counts, failures), not the fidelity fields, so a re-score keeps it.
- `resume_done` re-runs a control whose source's last record is no longer the one it names. A control that failed
  for want of a source is not done.
- analyze7 `control_problems` refuses (unless --allow-mixed) a control whose source moved on, or one recorded
  before matched_source.
- Test (test_studio_draft): infra-failed and other-version sources refused, a usable one named, a re-run source
  un-does the control, analyze7 names it.

**(5) The learned prior** (run_studio, run7, analyze7).
- On dev a prior other than `layout_prior_devholdout.pkl` is refused unless `--i-know-prior-leaks`, recorded as
  `prior_leak` in every record. run7 does the same for its prior arm.
- prior_file is relative to the repository root in both harnesses.
- analyze7: several prior_sha in one arm, or a prior_leak record, is a mixing problem; arms side by side with
  different prior_sha is a cross-arm problem (--allow-cross-version).
- Tests (test_merge_review).

**(6) No-draft ablation exemplars** (drivers.run_fixed llm_plan / llm_loop).
- The exemplars call is `{k, min_sim: EX_MIN_SIM}` and the section is `exemplar_section`, as the method's.
- The config records brief, brief_version, exemplars_version, ex_min_sim and exemplar_transfer; the record lists
  the exemplars shown.
- Test: llm_plan with 3 exemplars on ar-4369 shows "# Arrangement of a similar official drawing ..." from ag-71
  (fails before the fix: no exemplars_version).

**(7) o2** (run_studio.o2).
- `exclude` leaves out final_selection.excluded and the loop's B_unmirrored, recorded as o2.excluded. On the
  reviewer's ar-2393 case the regret was 0.0651 over v1 = B_unmirrored; the selected v2 is the best selectable.
- rescore_dfx keeps o2.excluded.
- Test: a version better than the rest is left out when excluded.

**(8) rescore_dfx** (rescore_one).
- The input version is read from df_named.dfx_version. A version-2 record's own DF_X_v1 is compared, and recorded
  as rescore.input_version.
- o2.v1 is recomputed under version 1 from the same drawings instead of copying the old o2, whatever its version.
- Test: a v2 record reproduces v1 (fails before: v1_match False), and o2.v1 has the v1 scores.

**(9) run_direct.**
- Arm labels: llm_direct (the default rules), llm_direct-norules, llm_direct+rules<sha8>. Each has its own .jsonl,
  ledger and job directories.
- rules_sha is None without rules, which analyze7 reads as 'none'.
- New flags: --out-root (default runs/r7), --cache-dir (default $N2S_CACHE_DIR, else runs/r7/llm_cache) and
  --cache-mode. `main(argv, client_factory)` for tests.
- Test: a --no-rules run into a scratch root writes llm_direct-norules only.

**(10) run7.**
- --resume skips a pair only when its last record has this code_version and no error or infra_error, as the other
  three harnesses do.
- A dirty tree is refused without --allow-dirty. Records carry harness "run7".
- Tests: the resume rule, the dirty refusal, the prior refusal.

**(11) Derived configs.** `DERIVED_CONFIG` draft_only / draft_plan_only set exemplar_copy False, c_policy None and
c_gate None; draft_only also sets mirror None. These are the standalone runs' values. Test: derived and standalone
configs agree on these keys with C drawn (fails before: exemplar_copy True vs False).

**(12) BASELINES.md live commands.**
- `analyze7 --arms llm_direct,eeschematic` was refused (version-1 records; then code versions).
- The command block now gives both routes, each with its flags:
  - (a) re-score every arm into one root and tabulate with --allow-cross-version (the lead's decision);
  - (b) re-run at the draft arms' commit.

**(13) Statistics** (analyze7).
- The paired table adds the exact sign-test p and Holm-adjusted sign and Wilcoxon p.
- Holm families come from `--family NAME=arm,...` (repeatable; unnamed arms form 'all'). The table names the
  families.
- Test: sign p 5 W / 25 T = 0.0625; Holm on a hand case.

**(14) Selection score in the protocol.** Arm labels / Selection now lists the six terms: drawcheck, compactness,
prior_ll, labels excess, arrangement x W_ARRANGEMENT 4, and label_only -4. It also says that o2 leaves out
unselectable versions.

**(15) Hint precision.**
- The protocol names the exception: the quoted "95%" was measured on the dev_confirm90 drawings (out of sample for
  the hold-out prior, but the evaluation pairs).
- New figure, measured offline: on the 41 held-out dev pairs that are not evaluation pairs (exact references), the
  default hints match in 99.4% (834 lines; 20 family siblings 99.1%, 21 near duplicates 100%). The quoted 95% is
  the lower figure and is kept, so no prompt changes.
- The prompts.py comment now gives the re-measured 3,824 lines at 95.5% (x 93.5%, y 95.8%).

**(16) Exemplars of dev evaluation pairs** (topo_sim.exemplars).
- Over all 90 dev_confirm90 queries, 5 had another evaluation pair as their top exemplar: ag-1047 / ag-1077
  (0.715), ag-2455 / ag-2456 (0.916), ag-3257 -> ag-3352 (0.641).
- Fix (option a): a held-out dev query (in `holdout_set()`, cached `holdout_ids`) sees no held-out pair, as the
  prior and the conventions already do. Val / test queries, non-held-out dev pairs and a user's netlist keep the
  pool.
- At min_sim 0.6, 6 of the 90 change their top-3. The top exemplar is now ag-2451 for ag-2455 / ag-2456 and
  ag-3254 for ag-3257; ag-1047 / ag-1077 have none. C follows (it uses the same look-up).
- Test (test_holdout). The r1 / r5 offline exemplar numbers were made with the old pool; they are not re-run here.

**(17) Components of the method** (protocol).
- The ablation list now has -nobrief and, for each merged component the lead keeps, -nocopy, -nomirror and
  -nocheck; R4 and W_ARRANGEMENT have no knob and are ablated offline.
- A "Components of the method" slot records that the lead's decision on C, B', R4, the arrangement checks and
  W_ARRANGEMENT is **not yet recorded**; it must be before the live dev_confirm90 run. The C-policy paragraph
  applies only if C stays.

**Prompts changed by this work** (a live re-run misses the cache for these):
- brief v2 on decks where a K winding was a converter inductor, plus the converter rates quoted on every converter
  pair (86% / 90% -> 87% / 92%);
- llm_plan / llm_loop with exemplars;
- dev evaluation pairs whose exemplar pool changed (6 of 90);
- EEschematic wire_correct prompts listing two or more devices.
House rules and mechanics_sha are unchanged.

Tests: tests/round7 636 passed, 1 xfailed (18 new: test_merge_review.py 7, test_role_blocks 2, test_merge_llm 2,
test_studio_draft 3, test_conventions_r9 1, test_eeschematic7 1, test_dfx_rescore 1, test_holdout 1);
tests/test_eeschematic_offline.py 11 passed.

## 2026-11-22: readability merge, the switched-capacitor type check over the whole dev type
- **Merged.** r7-readability is in the dev branch (03d8ddd5, 799 passed). The final xschem gate at 04407e42 on
  dev_confirm90 gave 89/90 deliverable per arm.
- **The one failure (F6) is fixed** (edafa7b8). An empty quoted source value `""` is now dropped at parse time, and
  lt_Notch_and_band_suppress_filters is deliverable.
- **The gate's one failed type check:** switched_capacitor −0.029 on dev_confirm90 (rules and prior). It rests on 3
  pairs. All of it is i2n-1880 (−0.086), whose official drawing wires the 3 nets the new label policy (s3) labels.
  In exchange, crossings went 25 → 3 and bends 112 → 74. The pair loses under DF-X v2 as well (label_f1 1.0 → 0.4).
- **Re-check over every exact-reference dev pair of the type.** Deterministic: the s0 code copy against the readability
  HEAD, both drawings re-scored under DF-X v2 with the merged fidelity.py.
  - rules, switched_capacitor (n 36): −0.0040 [−0.0166, +0.0078], 6 W / 22 T / 8 L, crossings −3.75, bends −7.6.
  - rules, small_signal_model (n 150; −0.016 on confirm90): +0.0059 [+0.0019, +0.0106].
  - oracle: switched_capacitor +0.075, small_signal_model +0.104.
- **Verdict.** The type loss is not beyond the 0.02 margin over the type's dev population, so the merge stands. The
  i2n-1880 trade (labels against wiring on a drawing whose designer wired everything) is listed as a known case for
  the label policy.

## 2026-11-22: components re-measured on the merged engine; brief, C, W_ARRANGEMENT and R4 out, B' in
- **Offline run.** scripts/r7/mirror_offline.py re-staged the 90 dev_confirm90 drafts (LLM-direct's, no context;
  /home/user/n2s_llm/runs/r1/dev/llm_draft-noprior-nobrief-noex) through the merged engine into runs/r8_offline/noctx.
  No model calls. Tables: results/r8/components_offline.md.
- **Realisation A → B.**
  - DF-X +0.0111 [+0.0044, +0.0186], 39 W / 16 L, p 0.002.
  - Readability: crossings +0.60, bends +6.0, util −0.014. It fails non-inferiority.
- **B → B' (mirror post-pass).** DF-X +0.0068 [+0.0027, +0.0118], 23 W / 10 L, p 0.006, pair_recall +0.108.
  Non-inferior: crossings +0.21 (upper +0.41), bends +0.59 (upper +1.33), util −0.006 (lower −0.012).
- **B → B4 (R4).**
  - DF-X +0.0037, 16 W / 2 L, p 0.002, label_f1 +0.035.
  - Crossings +0.39 [+0.11, +0.74], bends +4.1 [+1.7, +7.3]. It fails non-inferiority.
- **Decisions** (EXPERIMENT_PROTOCOL "Components of the method"):
  - the brief text out (4f2941eb);
  - C opt-in (`-copy`);
  - W_ARRANGEMENT 0;
  - R4 opt-in (`plan_from_drawing(wire_internal=True)`);
  - B' in;
  - the arrangement checks pending their live `-nocheck` ablation;
  - realisation in, with a design task: make B readability non-inferior to A.
- **Side effect.** The oracle arms read plans through plan_from_drawing, so they no longer drop internal label nets
  either. That is the behaviour the readability gate measured: the readability branch predates R4.

## 2026-11-22: A-ports, a port-only repair of the draft (negative result)
- **Question.** Candidate B gains DF-X over the draft A almost only through port_side (+0.063 of +0.011 DF-X), while
  re-routing every net (+6 bends). Can an editor-level repair get the port gain and keep Claude's wiring?
- **The repair** (n2s.studio.portedge, scripts/r8/port_edge_offline.py). Each port glyph moves to the drawing edge on
  its own side, level with its net's nearest pin (ops move_label). Every version goes through the full gate.
- **Result** on the 90 dev_confirm90 drafts, A → A-ports:
  - DF-X +0.0012 [−0.0000, +0.0027], 9 pairs differ, p 0.12;
  - port_side +0.010 (B: +0.063);
  - bends +1.24 [+0.88, +1.63], crossings +0.36;
  - 5 of 89 deliverable drafts became undeliverable (their edits are refused by the gate and fall back).
- **Why it fails.** B's port side comes from the engine placing the whole drawing around the port. On a corner port
  the side changes (i2n-1880: input T → L, as the official) only through that re-placement.
- **Decision.** Not part of the method. Realisation stays a measured fidelity / readability trade-off, chosen per pair
  by the selection, with -norealise as its ablation.

## 2026-11-22: probe30 head-to-head (83eefe70), AMSchem faults, and offline selection (negative)
- **Head-to-head** (`results/r8/probe30_head2head.md`, 30 dev_probe30 pairs, one commit for every arm but AMSchem):
  - the method `llm_draft_loop`: 30/30, DF-X 0.693; draft A alone 0.675; realised B 0.697;
  - LLM-direct: 30/30, 0.670 (paired −0.023 [−0.064, +0.016], 15 W / 13 L, n.s.);
  - rules 0.552, prior 0.627, ELK 0.216 (25/30), VB planner 0.268, AC shelf 0.244, Weave 0.221;
  - oracle 0.866, oracle_pin 0.971.
- **AMSchem, first run: not a fair baseline.** Valid on 19/30. All 11 failures came from three faults in our
  re-implementation (BASELINES "AMSchem"): hierarchy, stateless repair, and validator veto. They are fixed in
  1ae03573, with two regression tests, and the AMSchem arms are re-run. The pre-fix records are kept as `*.prefix`.
- **Ours vs LLM-direct, per pair.**
  - The two win on different pairs, by up to 0.33 (ar-6206, ours) and 0.22 (lt_RC, direct).
  - lt_RC: our draft stacks R1 vertically on V1 and leaves OUT unlabelled. LLM-direct draws the textbook series-R,
    shunt-C chain. One pair, a guidance question for the dev_confirm90 per-type diagnosis (H1.4 "current flows
    down" vs H1.2 left-to-right signal flow on passive chains).
- **Offline selection study** (`scripts/r8/selection_offline.py`, `results/r8/selection_offline.md`, no model call).
  - Candidates: the method's final drawing, A, B, LLM-direct, prior and rules.
  - Oracle pick: 0.757 (+0.064); among the LLM candidates only: 0.732.
  - Reference-free pickers capture none of it:
    - MBR consensus +0.000;
    - consensus among the LLM candidates −0.003;
    - agreement with the prior +0.010.
  - As in round 6 (homogeneous plan samples): the per-pair variance is not identifiable without the reference.
    Selection is not the route to a larger gain; no component is added.

## 2026-11-22: validity by construction (candidate B from the unrepaired first draft)
- `results/r8/norepair_B.md`. A no-call replay: draft_plan_only, --repair 0, cache read-only.
- **Opus.** The first draft is valid on 23/30 pairs. B realised from it is valid on 29/30, at DF-X 0.681 with 1 call.
  For comparison: LLM-direct 0.670 at 1.4 calls; the repaired A 0.675.
- **Sonnet and Haiku** (5 pilot pairs each): first drafts valid 4/5 and 2/5; B valid 5/5 and 5/5.
- **Mechanism diagnostic for K2.** The engine turns the model's layout intent into a certified drawing whatever its
  drawing errors. This goes in the paper's mechanism table and in E3, the matched budget at 1 call.
- **Selection (K4) on probe30.**
  - The learned score picks A on 15/30 pairs, yet B > A on 18 and A > B on 5.
  - Always-B 0.697 > learned 0.692 > always-A 0.675; the oracle A/B pick is 0.701.
  - The score is readability-oriented (W_ARRANGEMENT 0), so it trades B's fidelity for A's compactness, and it also
    discards most look -> fix edits (8 pairs with applied edits revert to the base).
  - To be decided on all 90 pairs.
- **Look -> fix (K3) on probe30.** 38 rounds:
  - 10 pairs made no change;
  - the ops are mostly wire_net / flip / move_label / compact (readability);
  - loop vs pre-loop selection +0.001, 2 W / 3 L.

## 2026-11-22: AMSchem re-run, backbone pilot, and every version of the method on dev_confirm90 (offline)
- **AMSchem after the fixes** (probe30; BASELINES.md):
  - valid 30/30, DF-X 0.630 (before the fix: 0.397);
  - ours 0.693, difference +0.063 for ours, n.s. on 30 pairs after Holm;
  - our AMSchem metrics: S_cross 0.538 / S_bend 0.657 / S_rel 0.678 / S_orient 0.718, theirs 0.511 / 0.568 /
    0.660 / 0.732.
- **Backbone pilot** (5 pairs, results/r8/backbone_pilot.md, scripts/r8/backbone_table.py). Same code; only the
  model profile differs.

  | backbone | ours | B | LLM-direct | AMSchem |
  |---|---|---|---|---|
  | Opus | 0.566 | 0.561 | 0.528 | 0.581 |
  | Sonnet | 0.548 | 0.592 | 0.458 | 0.459 |
  | Haiku | 0.390 | 0.420 | 0.448 | 0.436 |

  - B (draft realised by the engine) beats the draft A on every backbone.
  - The learned selection throws that gain away: on Haiku it delivers A on 5/5 pairs.
- **Every version of the method's 90 sessions** (scripts/r8/versions_offline.py; results/r8/versions_offline90.md).
  Every version is read back from its saved file and scored.

  | policy | DF-X | crossings | bends |
  |---|---|---|---|
  | always A | 0.676 | 0.48 | 12.9 |
  | always B' | 0.697 | 1.07 | 18.1 |
  | pre-loop learned pick | 0.691 | 0.58 | 15.3 |
  | delivered (method) | 0.691 | 0.70 | 15.9 |
  | oracle A / B' | 0.706 | | |

  - **K3, look -> fix.**
    - On the 53 pairs where the loop made a version: DF-X +0.002, crossings +0.6, bends +4.1.
    - By parent: plan ops on B / B' give DF-X −0.003 with +1.1 crossings and +4.7 bends. Editor ops on A give
      +0.007 with +3.8 bends.
    - Only 13 of 63 loop versions read better than their parent; 28 read worse.
    - Cause: the request puts the convention (arrangement) findings first; it never shows crossings or bends; and a
      round is kept whatever it does to readability. Neutral on fidelity, harmful on readability.
  - **K4, learned selection.** It delivers A on 45 / 90 pairs. It is readability-oriented, but it still delivers the
    loop's worse versions on 17 pairs.
  - **A reference-free guard, offline.** Deliver B' unless it has more crossings than A, or more than 1.5 A + 2
    bends.
    - DF-X 0.691, crossings 0.39, bends 12.7, S_cross 0.594, S_bend 0.586.
    - The method gets the same DF-X with crossings 0.70 and bends 15.9.
    - The guard dominates the learned score and needs no score model.
- **Decision (component rule).** Both components are redesigned rather than removed: look -> fix is part of the goal
  (look at the real picture, fix, verify).
  - K4' is the guard: B' unless it reads worse than A by the rule above. Constants fixed now, before val.
  - K3' is a verified look -> fix:
    - it runs on the fidelity candidate B', not on the selection's pick;
    - the request shows the measured crossings (net pairs, places) and bend counts;
    - a round is kept only if the new version is deliverable and has no more crossings and no more bends than its
      base; otherwise it is undone and the next round is told why.

    The loop's job is to remove the reason the guard would refuse B'. Its matched control is the random-op control
    under the same acceptance.
  - Measured live on dev_confirm90 at one commit with the ablations. The drafts replay from the cache; only look
    calls are new.

## 2026-11-22: K3' / K4' live (814f47b6) - first pairs, and the cause of B''s worse wiring
- **K3' abstains under the strict acceptance rule.** On the first 8 pairs, 5 look rounds returned no operation.
  - Claude's own notes (ag-1080): "a round is kept only if it adds no crossings or bends. Any fold or rewiring big
    enough to fix (1) or (2) would almost certainly add bends, be undone, and use up drawing actions."
  - Stating the rule in the request turns the loop into abstention. The run finishes as planned and its numbers decide
    the next step.
- **Why B' reads worse than A (offline, the 83eefe70 sessions; no model call).**
  - **Label rollback.**
    - A plan label net is drawn all-or-nothing. When one of its pins has no room for its label, the whole net rolls
      back to a wire tree (n2s.labelpitch, mode "first", the default).
    - On 21 / 90 pairs some of the draft's label nets roll back in B', 1.7 nets per pair.
    - Those pairs have +1.67 crossings over A; the other 69 have +0.26.
    - Example: ag-1080's clocks CLK / CLKB and the latch output OUTP become wires across the drawing.
  - **Extra bends of B' over A, by net class.**

    | net class | extra bends |
    |---|---|
    | rails (the engine draws supply / ground glyphs) | −3.7 |
    | port nets (the tails to the edge: the price of B's port_side gain) | +3.3 |
    | rolled-back label nets | +1.3 |
    | internal signal nets | +4.3 |

  - The engine's mode "keep" (a wider rung where the labels fit; compaction removes the extra room) exists, but it
    is not the default and was never measured on draft plans.
  - Next: a no-call replay of draft_plan_only on dev_confirm90, "keep" vs "first" for pinned draft plans
    (runs/r8_lpkeep_dev).

## 2026-11-22: K2 fix in, K3 out, the method is llm_draft (C2 = 1b8a23e4)
- **K2 fix** (results/r8/k2_label_keep.md; scripts/r8/paired_records.py). A no-call replay of the 90 dev_confirm90
  drafts.
  - Pinned draft plans now ask for label_pitch "keep".
  - B': DF-X +0.0032 [+0.0013, +0.0055] (p 0.003, 17 better / 3 worse), crossings −0.26 [−0.42, −0.11], bends −1.56
    [−2.41, −0.81], util −0.0017. Non-inferior.
  - The replay at 814f47b6 reproduced the 83eefe70 B' exactly (DF-X identical on 90 / 90). The pipeline is
    deterministic given the cached drafts.
- **Guard K4' with the fix, offline.**

  | policy | DF-X | crossings | bends |
  |---|---|---|---|
  | guard | 0.694 | 0.39 | 12.1 |
  | always B' | 0.701 | 0.81 | 16.6 |
  | always A | 0.676 | 0.48 | 12.9 |
  | the 83eefe70 method | 0.691 | 0.70 | 15.9 |

  The guard gives A on 42 / 90 pairs.
- **K3' verified loop.** Lane K stopped after 40 pairs: the delivered drawing changed on 0 of 38.
  - Rounds: 15 without operations (abstention), 12 rejected, 8 kept. Of the kept rounds, 8 changed nothing
    measurable and 2 read better but stayed worse than A, so the guard gave A.
  - K3 is out of the method (EXPERIMENT_PROTOCOL "Components after the live dev_confirm90 run").
  - The look -> fix -> verify cycle stays in K1's repair, which shows the picture of the saved file and the gate's
    blame.
- **Lane I stopped.** Its ablations ran the old loop, whose prompts no future method sends. Replaced by lane L: the K1
  ablations as no-loop `llm_draft-<knob>` arms. Their drafts are cached the same way and replay at C2.
- **C2 (1b8a23e4).**
  - Dev: replays of the method and its K2 / K4' ablations plus the deterministic arms (runs/r8_c2_1b8a23e4,
    read-only cache).
  - Val60 go/no-go: live drafts, then replays (runs/r8_c2_1b8a23e4_val).

## 2026-11-22: dev_confirm90 at C2 (results/r8/dev90_c2*.md; no live calls)
- **Method `llm_draft`:** DF-X 0.694, 90/90 deliverable, crossings 0.39, bends 12.1, 1.32 calls. The offline replay
  is reproduced exactly.
- **Ablations, paired.** DF-X Holm within the ablation family; readability from dev90_c2_ablations.md.

  | ablation | DF-X | readability | verdict |
  |---|---|---|---|
  | `draft_only` (no K2) | −0.018 [−0.028, −0.009], Holm p 0.002 | crossings +0.09 | K2 is the significant component |
  | `-nosel` (no guard, always B') | +0.007 [0.000, +0.014], n.s. | crossings +0.42, bends +4.5 (both p < 0.001), util −0.015 | the guard trades an n.s. 0.007 of fidelity for readability |
  | `-learnsel` (the learned score) | −0.001 | crossings +0.11, bends +2.7 (p 0.001) | the guard dominates it |
  | `-nomirror` | −0.004, n.s. (4 W / 14 L) | | |
  | `-lpfirst` | −0.003, n.s. | bends +0.6 | through the guard the K2 fix shrinks: the guard gives A wherever B' still reads worse |

- **External layout tools (same gate):** ELK 0.243, VB planner 0.247, AC shelf 0.244, Weave 0.165. Engine references:
  rules 0.510, prior 0.564, oracle 0.868, oracle_pin 0.960.
  - oracle_pin rises with the K2 fix: its pinned plans keep their label nets too.
  - With the official arrangement the engine almost reproduces the official drawing. The bottleneck is the
    draft's layout intent.
- **LLM-direct at C2** (replayed, 90 / 90 deliverable): 0.672.
  - Ours − LLM-direct +0.022 [−0.002, +0.046], 42 W / 40 L, Wilcoxon p 0.18: not significant on dev.
  - Readability: crossings equal; bends +1.0 n.s.; util −0.015 (LLM-direct packs tighter).
  - The draft A alone (0.676) is level with LLM-direct, so the gain is K2 plus the guard.
  - Per-pair draft variance (SD about 0.05 per draft) leaves 90 pairs without power for an effect of 0.02. The
    pre-registered test_llm (573) has it. Reported as is.

## 2026-11-22: val60 go/no-go at C2 (results/r8/val60_c2*.md); go, freeze
- **Method:** DF-X 0.652, 60/60 deliverable, crossings 0.23, bends 10.2, 1.40 calls (live drafts; the ablations are
  replays of the same drafts).
- **Ablations, paired** (Holm within K2 and within K4').

  | ablation | val60 DF-X | val60 readability | dev90 DF-X |
  |---|---|---|---|
  | `draft_only` (no K2) | −0.003 [−0.011, +0.005], n.s. | crossings +0.10, bends +1.8 | −0.018, Holm p 0.002 |
  | `-nosel` (always B') | +0.007 [0.000, +0.014], p 0.056 | crossings +0.45, bends +7.7, util −0.018 | +0.007 |
  | `-learnsel` | +0.002, n.s. | crossings +0.13, bends +3.3, util −0.020 | −0.001 |
  | `-nomirror` | −0.003, n.s. | bends +0.6 | −0.004 |
  | `-lpfirst` | −0.001, n.s. | bends +0.95 | −0.003 |

- **Why K2 shrinks on val.**
  - The guard gives B' on 24 / 60 val pairs, against 48 / 90 on dev.
  - Where B' is delivered, its gain over the draft is +0.007 on val, against +0.028 to +0.042 on dev.
  - The val drafts already put devices and ports nearer the official arrangement. The test_llm replay of
    `draft_only` (573 pairs, no extra call) decides K2.
  - On AMSchem's metrics the draft alone scores higher S_rel (+0.015, p 0.03) and S_orient (+0.023, p 0.05) on val,
    as on dev (S_rel +0.013). K2 trades AMSchem's relative-position score for DF-X; reported.
- **Type check** (losses beyond 0.02 on val60):
  - K2 on data_converter −0.032 (6 pairs); dev −0.002.
  - The guard on current_mirror −0.022 (5); dev −0.001.
  - The guard on power −0.024 (4); dev −0.018 on 17.
  - The guard's cost sits on power and switched-capacitor circuits on both splits. It is reported by type. Not
    blocking (EXPERIMENT_PROTOCOL "Val60 go/no-go at C2").
- **Decision: go.**
  - The method is `llm_draft` at C2.
  - Freeze tag `r8-freeze` = C2 + run_direct's `--i-am-frozen` / `--subset` for the locked splits.
  - EEschematic's test subset is pre-registered: `test_eesch`, 30 pairs, longest-prefix rule.
  - Test coverage and run order are in the protocol.
- **Pending at the freeze:** LLM-direct and the deterministic arms on val60 (lane V); AMSchem on rest60 (lane J); the
  K1 ablations on dev (lane L, 814f47b6 drafts, replayed at C2 when done).
- **Disk.** The session's disk allowance had 0.5 GB left.
  - Removed the finished worktrees n2s_run, n2s_pilot, n2s_lp, n2s_llm and n2s_read. n2s_lp's uncommitted label-keep
    diff is saved as runs/r8_lpkeep_dev/n2s_lp_keep.diff.
  - Removed 9,852 stale xschem home directories from /tmp.
  - The superseded round-6 run directories are packed as runs/_archive_r6/<run>.tar.xz. Each archive is verified by
    `xz -t` and by an entry count before its directory is removed.

## 2026-11-22: val60 references at C2 (results/r8/val60_c2.md, val60_c2_vs_direct.md)
- **All 13 arms, 60/60 pairs.**

  | arm | DF-X | success |
  |---|---|---|
  | ours | 0.652 | 1.000 |
  | LLM-direct | 0.622 | 1.000 |
  | prior | 0.575 | 1.000 |
  | rules | 0.517 | 1.000 |
  | ELK | 0.251 | 0.817 |
  | Weave | 0.132 | 0.733 |
  | oracle | 0.855 | 1.000 |
  | oracle_pin | 0.954 | 1.000 |

- **Ours − LLM-direct: +0.030 [+0.000, +0.059], 40 W / 17 L, Wilcoxon p 0.020.** Significant under the rule (on dev,
  +0.022, p 0.18).
  - Readability: crossings −0.20 and bends −1.25, both n.s.; util +0.006.
  - LLM-direct scores higher on AMSchem's S_bend (−0.065, p 0.04).
  - LLM-direct used 1.18 calls and 15.6k output tokens per pair; the method 1.40 calls and 17k.
- The pre-registered test (test_llm, 573) is running at r8-freeze (lane T2).
- **AMSchem x3 at C2** replays the 1ae03573 drafts with N2S_CACHE_MODE=read (lane A). The first 32 records
  reproduce the originals exactly.

## 2026-11-22: K1 ablations on dev90 at C2 (results/r8/dev90_c2_k1.md; replays of lane L's drafts, no live calls)

| ablation | DF-X (Holm within K1) | readability (without the component) |
|---|---|---|
| `-norules` | −0.043 [−0.069, −0.018], Holm p 0.016: significant | bends −3.2 (p 0.003), util −0.020 |
| `-noex` | −0.017 [−0.034, −0.003], Holm p 0.13: n.s. | neutral |
| `-noprior` | +0.003, n.s. (43 W / 35 L) | util +0.015 (p 0.007), bends −1.4 n.s. |
| `-nocheck` | +0.004; 3 pairs differ | neutral |

- **House rules** are K1's significant part. They also cost readability: the drafts they steer bend more. They
  are reported as a fidelity / readability trade.
- **The learned-prior hints and the arrangement checks are neutral on dev.** The prior even costs some compactness.
  - The goal asks for neutral components to be removed or redesigned.
  - The method is frozen and its test run is under way (lane T2), so they are not removed now: the freeze stands.
  - The pre-registered test_ablation150 run decides. If they are neutral there too, the paper reports them as neutral
    components, credits nothing to them, and names the simpler method as equivalent.
  - A later version drops them.
- `-noex` misses significance on dev; test_ablation150 has the power the 90 pairs lack.

## 2026-11-22: AMSchem x3 replayed at C2; a harness fault in run_amschem's re-runs
- **Replay** (lane A, N2S_CACHE_MODE=read):
  - amschem and amschem_direct reproduce all 90 records exactly.
  - amschem_direct_fewshot reproduces 76 and misses the cache on 14. Its few-shot exemplars are the official
    arrangement redrawn by our engine with pinned slots, and the K2 label fix (C2) changes how pinned plans draw label
    nets. So these 14 prompts really differ.
  - The 14 are re-run live at C2, one call each (lane A2).
- **Fault.** run_amschem used run_eesch's job-directory guard, which accepts only run_eesch records. So run_amschem
  could never re-run a pair of its own: the re-run of an infrastructure failure was refused.
  - Fixed: `guard_dir(path, harness=...)`, and run_amschem passes its own name (test in tests/round8/test_amschem7.py).
  - The frozen worktree (r8-freeze) keeps its code, since a fresh run is unaffected. On it, an infrastructure failure
    is re-run by removing that job directory first, only when its record is run_amschem's with an infra_error (what
    the guard exists to allow), then `--resume`. The same was done for the 14 here.

## 2026-11-22: the complete dev90 table at one commit, C2 (results/r8/dev90_c2_full.md; 22 arms, 90 pairs)
- **Ours 0.694** (1.32 calls) against the external baselines, in one Holm family:

  | baseline | DF-X | ours − baseline | wins / losses for ours | Holm p | calls |
  |---|---|---|---|---|---|
  | AMSchem 3-stage | 0.625 | +0.068 [+0.036, +0.101] | 58 / 28 | 0.0003 | 6.9 |
  | AMSchem Direct-IR | 0.490 | +0.204 | | < 1e-4 | 1 |
  | AMSchem Direct-IR + few-shot | 0.572 | +0.122 | | < 1e-4 | 1 |
  | LLM-direct | 0.672 | +0.022 | 42 / 40 | 0.18, n.s. | 1.31 |
  | ELK | 0.243 | | | | |
  | VB planner | 0.247 | | | | |
  | AC shelf | 0.244 | | | | |
  | Weave | 0.165 | | | | |

- **On AMSchem's own metrics** (n2s.amschem_metrics; invalid outputs 0), ours and AMSchem 3-stage:

  | metric | ours | AMSchem |
  |---|---|---|
  | Valid | 100% | 98.9% |
  | S_cross | 0.594 | 0.551 |
  | S_bend | 0.600 | 0.546 |
  | S_rel | 0.695 | 0.647 (paired p 0.047) |
  | S_orient | 0.730 | 0.703 |

  - Against AMSchem, ours has 1.1 fewer crossings (p 0.002) and port_side +0.071.
  - LLM-direct has the best S_cross, 0.624.
- **Engine references:** rules 0.510, prior 0.564, oracle 0.868, oracle_pin 0.960.
- The test-split versions of these comparisons are pre-registered and running at r8-freeze.

## 2026-11-22: TEST, test_llm (573) at r8-freeze: the method, its K2 / K4' replays and the deterministic arms
Sources: results/r8/test_llm_method.md (Holm families) and test_llm_ablations_k2k4.md (paired readability). These
are pre-registered comparisons, read once at the frozen tag.
- **The method:** DF-X 0.734, 573/573 deliverable, crossings 0.19, bends 6.8, util 0.225, 1.17 calls per pair. No
  infrastructure failure.
- **K2 and K4', paired with the method:**

  | ablation | DF-X | Holm p | readability and AMSchem metrics |
  |---|---|---|---|
  | `draft_only` (no K2) | −0.009 [−0.013, −0.004] | 0.002 | crossings +0.037 (p 0.0004), bends n.s., S_rel +0.015 (p < 1e-4) |
  | `-nomirror` | −0.0014 | 0.020 | |
  | `-lpfirst` (no K2 fix) | −0.0012 | 0.004 | crossings +0.012 |
  | `-nosel` (no guard) | +0.002, n.s. | 0.30 | crossings +0.29, bends +3.4, util −0.010, S_rel −0.007, S_orient −0.010, all p < 0.001 |
  | `-learnsel` | −0.004, n.s. | 0.30 | crossings +0.12, bends +1.0 (p < 1e-4) |

  - K2 is confirmed on test. The draft alone keeps more of AMSchem's S_rel, so that trade is reported.
  - B' and the K2 fix are small but significant.
  - The guard costs no significant fidelity on test. It improves readability and AMSchem's S_rel / S_orient.
  - The learned score is dominated again.
- **Deterministic arms on the same 573 pairs:**

  | group | arm | DF-X |
  |---|---|---|
  | engine reference | rules | 0.568 |
  | engine reference | prior | 0.629 |
  | ceiling diagnostic | oracle | 0.891 |
  | ceiling diagnostic | oracle_pin | 0.964 |
  | external | ELK | 0.323 |
  | external | VB planner | 0.311 |
  | external | AC shelf | 0.282 |
  | external | Weave | 0.218 |

  Every external tool is below ours on 548–558 of the 573 pairs.
- **Next** (lane T2): LLM-direct on test_llm, the pre-registered main comparison; then Core40.

## 2026-11-22: TEST, the pre-registered main comparison: the method against LLM-direct on test_llm (573)
Sources: results/r8/test_llm_vs_direct.md (paired) and test_llm_method.md (the ext family with Holm).
- **Ours − LLM-direct: +0.030 [+0.020, +0.040], 298 W / 68 T / 207 L, Wilcoxon p < 1e-4.**
  - Both 573/573 deliverable, no infrastructure failure.
  - Same cost: 1.17 calls each; output tokens 17k (ours) and 9.0k.
- **Readability.**
  - Crossings +0.016, n.s.
  - Bends −0.60 [−1.15, −0.09], Wilcoxon p 0.095.
  - util −0.010: LLM-direct packs tighter.
  - port_side +0.026 (p 0.004). On AMSchem's metrics, S_cross +0.022, the rest n.s.
- **By source:**

  | source | pairs | ours | LLM-direct | ours − LLM-direct |
  |---|---|---|---|---|
  | AnalogGenie | 194 | 0.707 | 0.655 | +0.052 |
  | AnalogRetriever | 211 | 0.766 | 0.738 | +0.028 |
  | AMSNet | 56 | 0.801 | 0.772 | +0.029 |
  | Image2Net | 97 | 0.675 | 0.679 | −0.004 |
  | CircuitThink | 15 | 0.759 | 0.770 | −0.011 |

- **By tier:**

  | tier | pairs | ours − LLM-direct |
  |---|---|---|
  | simple | 371 | +0.030 |
  | medium | 152 | +0.023 |
  | complex | 50 | +0.043 |

- Dev (+0.022, p 0.18) was underpowered, as recorded before the run. Val60 (+0.030, p 0.020) and test agree.

## 2026-11-22: B3, the engine runs out of memory on the flattened 978-device design
- The rules arm on `alf_mimo_bulk` (ALIGN mimo_bulk flattened, 978 devices) was killed by the kernel's memory
  cgroup at 12.7 GB resident; the container has 15 GB. The multiprocessing pool then waited for the lost task for
  6.7 hours.
- The same design as shipped (`al_mimo_bulk`: 2 top-level instances of 20 sub-circuits, cells drawn separately)
  completed. Hierarchy keeps the design tractable. This is an E4 / E8 result and is reported as one, with the
  failure counted.
- Lane B3d2 runs each arm on the other 49 pairs, then `alf_mimo_bulk` alone under an 8 GB address-space limit and a
  4-hour timeout. A MemoryError is recorded by the harness as the pair's failure; a timeout is recorded by hand in
  the B3 table.

## 2026-11-22: TEST, B1 Core40 (AMSchem's benchmark), every arm at r8-freeze
Sources: results/r8/core40.md (DF-X with Holm families) and core40_amschem_format.md (AMSchem's Table II layout,
with their reported rows as context).
- **DF-X:**

  | arm | DF-X | ours − arm | Holm p |
  |---|---|---|---|
  | ours | 0.755 (40/40) | | |
  | AMSchem 3-stage | 0.686 (valid 38/40, 6.95 calls) | +0.068 [+0.022, +0.122] | 0.006 |
  | LLM-direct | 0.723 | +0.032 | 0.10, n.s. on 40 |
  | Direct-IR | 0.524 | | |
  | Direct-IR + few-shot | 0.326 | | |
  | ELK | 0.291 | | |
  | VB planner | 0.340 | | |
  | AC shelf | 0.270 | | |
  | Weave | 0.124 | | |
  | rules | 0.610 | | |
  | prior | 0.673 | | |
  | oracle | 0.900 | | |
  | oracle_pin | 0.964 | | |

  The K2 / K4' ablations are all n.s. on 40 cases.
- **AMSchem's metrics, by tier (easy / medium / hard):**
  - Ours: Valid 100 / 100 / 100. S_rel 0.728 / 0.748 / 0.803. S_orient 0.850 / 0.761 / 0.797. S_bend 0.605 /
    0.560 / 0.708. S_cross 0.385 / 0.400 / 0.202.
  - Our AMSchem re-implementation: Valid 92.3 / 100 / 85.7; S_rel 0.653 / 0.717 / 0.691.
  - LLM-direct is close to ours; it is higher on S_cross and on S_rel easy.
- **Against AMSchem's reported best** (Gemini-3.1-pro; their renderer and validator; context, not paired):
  - Valid 100 / 90.0 / 71.4. S_rel 0.716 / 0.615 / 0.500. S_orient 0.852 / 0.658 / 0.503.
  - Ours is higher on Valid, S_rel, S_orient (medium, hard) and S_bend (medium, hard).
  - Ours is lower on S_cross medium and hard (0.400 / 0.202 against 0.441 / 0.362).
  - Our Weave run (valid 61.5 / 85.0 / 28.6) reproduces their Weave row (69.2 / 60.0 / 28.6) closely.
- **Few-shot validity 45%** (dev 95.6%). Every failure is a MOS body pin drawn on the wrong net: Core40 ties bodies
  to sources on named nets, while the dev exemplars mostly tie them to the rails, and the model copies the exemplar.
  This is the model's failure, not the harness's. AMSchem's paper shows the same collapse with few-shot (Opus 4.8:
  53.8 / 15.0 / 0.0).

## 2026-11-23: B3 deterministic arms, run 1 (40eb51eb), and the I/O faults it exposed
- **Run 1, as registered** (results/r8/b3_align_deterministic.md, scripts/r8/b3_table.py; 50 pairs):

  | arm | deliverable |
  |---|---|
  | rules | 41 |
  | prior | 42 |
  | Weave | 41 |
  | AC shelf | 39 |
  | ELK | 38 |
  | VB planner | 32 |

  Above 63 devices (4 pairs): rules 1, prior 1, ELK 1, AC shelf 2, VB planner 0, Weave 0. The flattened 978-device
  design runs out of memory in our engine (MemoryError under the 8 GB cap).
- **Failures shared by every arm are faults of our netlist and drawing I/O.**
  1. **Backslash continuations.** HSPICE / Spectre continuation by a trailing backslash was not joined, so
     `xI1<1> ... \` read the backslash as the model. Fixed: n2s.netlist._join_continuations.
  2. **XML characters in names.** Names with XML characters (bus bits `o<1>`) were written unescaped into the
     draw.io stencil XML, and reading it back failed. Fixed: n2s.symbols._stencil_xml escapes names, roles and text.

  Tests: tests/round8/test_align_io.py. A diagnostic re-run (scratch root, not a result) clears al_VCO_type2_65 and
  al_powertrain_binary.
- **Open faults, still to fix:**
  1. Instances of one cell get block symbols of different widths when their instance names differ in length
     (GeometryMismatch: mimo_bulk, test_vga).
  2. Bus-bit instance names (`xI6<1>`) inside xschem: devices go missing or nets split (vco_dtype_12 x2).
  3. Body nets split inside cells (linear_equalizer): not yet diagnosed.
- **No B1 / B2 result is affected.**
  - No test or Core40 input has a trailing backslash or an angle bracket; only three dev / val decks have bus bits.
  - Every frozen test and Core40 record is deliverable, and none fails on these faults.
  - The plan: fix the open faults; check by replay that B2 / B1 drawings stay byte-identical; re-run B3 at the fix
    commit as run 2. Both runs are reported, and the fixes are named.
- **Two more B3 faults fixed (2026-11-23):**
  1. **Block widths.** `realize.block_name_widths` sized a cell's block symbol from the longest instance name in the
     scope being drawn only. Instances of one definition in different parent cells could get different widths, and
     xschem_hier refused them (GeometryMismatch). It now uses the design-wide map, `Circuit.design_block_names`, set
     by `cell_circuit`.
  2. **Behavioural cells.** `xschem_hier.behavioural_cells` read each `.subckt` body from just after the cell name, so
     a header whose first port starts with b/B (`diff2sing_v1 B VDD ...`, `bias`, `bp`) counted as a B card. Such a
     cell was drawn as an opaque block. It now reads the joined card lines.
     - Before the fix it misflagged 5 test decks (ar-40, ar-41, ar-473, ar-6096, ar-9; only ar-41 is in test_llm;
       none in Core40) and 13 dev / val decks. Each time the cell was `dut`, whose header starts with a b-named port. On those, one cell was drawn as an opaque block. The drawing stayed deliverable, and
       DF-X scores the top level, so the frozen fidelity numbers stand.
     - The hierarchy experiment (E8) counts those cells as not preserved at the freeze.

  Tests: tests/round8/test_align_io.py; the full round-7 / round-8 suites pass (820).
- **B1 / B2 invariance of the fixes (EXPERIMENT_PROTOCOL "Run 2"):**
  - The rules arm was replayed at c4d5a81c on 127 test pairs: the 122 hierarchical test_llm pairs plus ar-40,
    ar-41, ar-473, ar-6096 and ar-9.
  - All 127 are deliverable, and all 127 top-level saved files are byte-identical (sha) to the r8-freeze records.
    The fixes change no drawing that the B2 numbers score.
  - B3 run 2 (runs/r8_b3_c4d5a81c) started after the replay.

## 2026-11-23: TEST, AMSchem x3 on test_ablation150 at r8-freeze (results/r8/test_ablation150_external.md)
Same 150 pairs (50 per tier) for every arm. The method and LLM-direct records are those of the test_llm run.

| arm | DF-X | calls | ours − arm | wins / losses for ours | Holm p |
|---|---|---|---|---|---|
| ours | 0.698 | 1.33 | | | |
| AMSchem 3-stage | 0.643 (valid 150/150) | 7.1 | +0.055 [+0.031, +0.077] | 100 / 46 | < 1e-4 |
| LLM-direct | 0.653 | 1.32 | +0.045 [+0.025, +0.066] | 88 / 51 | < 1e-4 |
| Direct-IR | 0.468 | 1 | | | |
| Direct-IR + few-shot | 0.549 | 1 | | | |

- **AMSchem's metrics, ours and AMSchem 3-stage:**

  | metric | ours | AMSchem |
  |---|---|---|
  | Valid | 100% | 100% |
  | S_cross | 0.567 | 0.616 |
  | S_bend | 0.584 | 0.546 |
  | S_rel | 0.705 | 0.674 |
  | S_orient | 0.715 | 0.703 |

  - AMSchem draws more crossings (1.07 against 0.29), but they are closer to the reference counts. S_cross rewards
    matching the reference's count, and the references do have crossings. It is reported as AMSchem's lead on that
    metric.
- **The same comparison elsewhere:** dev90 +0.068, Core40 +0.068, test_ablation150 +0.055, all significant.

## 2026-11-23: B3 run 2, the deterministic arms at c4d5a81c (results/r8/b3_align_deterministic_run2.md)
- **Deliverable of 50, run 1 → run 2:**

  | arm | run 1 | run 2 |
  |---|---|---|
  | rules | 41 | 43 |
  | prior | 42 | 43 |
  | Weave | 41 | 44 |
  | VB planner | 32 | 33 |
  | ELK | 38 | 38 |
  | AC shelf | 39 | 39 |

  Above 63 devices: rules 2 of 4, prior 1, AC shelf 2, ELK 1, VB planner 0, Weave 0.
- **Open faults, counted as failures:**
  1. **Nested bus-bit instances.** A bus-bit instance two levels down (`xI0.xI1<1>.MN33`, the three vco_dtype_12
     designs) splits nets when the saved hierarchy is netlisted. One level works (tested).
  2. **mimo_bulk as shipped.** The net `_net17` is split across cells.
  3. **Engine limits.** The flattened 978-device design runs out of memory. Placement of the flattened
     powertrain_binary (63 devices) is infeasible within the time limit.
  4. **linear_equalizer** fails in the rules arm only.
  5. **test_vga** fails in the prior arm only (a net split).
- The model arms of B3 run at c4d5a81c after stage 6 (lane B3m).

## 2026-11-23: TEST, the K1 ablations on test_ablation150 at r8-freeze (results/r8/test_ablation150_k1.md)

| ablation | DF-X (Holm within K1) | readability without the component | verdict |
|---|---|---|---|
| `-norules` | −0.041 [−0.062, −0.020], Holm p 0.0008 | bends −1.2 (p 0.005), util −0.021 | house rules: significant; they cost about 1 bend and add compactness |
| `-noex` | −0.016 [−0.026, −0.006], Holm p 0.009 | neutral; S_rel −0.024 | exemplars: significant on test (dev −0.017, n.s.) |
| `-noprior` | −0.011, Holm p 0.49 (65 W / 67 L) | neutral | the prior hints are neutral on dev and test |
| `-nocheck` | −0.004; 6 pairs differ, Holm 0.13 | bends −1.4 on the 6 | the arrangement checks are neutral |

- **Every component of the frozen method, measured on test:**
  - *Kept, with significant gains:* K1's house rules and exemplars; K2 realisation (+0.009) with B' and the label fix;
    the K4' guard (readability, at no fidelity cost).
  - *Neutral on both splits:* the prior hints and the arrangement checks. The goal asks for them to be removed. They
    stay in the frozen method, credited with nothing, and a later version drops them. The method minus both is
    expected to be equivalent: each removal alone is n.s.
- The test runs that remain are EEschematic on test_eesch (lane T3 stage 6, running) and B3's model arms (lane B3m).

## 2026-11-23: CORRECTION to "B3, the engine runs out of memory on the flattened 978-device design"
- That entry said the hierarchical mimo_bulk (`al_mimo_bulk`) "completed". It did not. The 49 "done" pairs had
  records, not deliverable drawings. al_mimo_bulk failed in every arm: in run 1 on the XML fault, in run 2 on a net
  split across cells.
- **The 978-device design, as measured:**
  - No arm delivers it hierarchical.
  - Flattened, ELK and AC shelf deliver it; our engine runs out of memory.
- **The 156-device test_vga:** rules delivers it in both views. prior, AC shelf and ELK deliver at most the flattened
  view, Weave neither.
- **The 63-device powertrain_binary:** rules and prior deliver it hierarchical but not flattened (placement
  infeasible within the time limit).

## 2026-11-23: TEST, EEschematic on test_eesch (30) at r8-freeze (results/r8/test_eesch30.md); the test run is complete
- **EEschematic:**
  - 3 of 30 deliverable, all 30 pairs run: the whole pre-registered subset.
  - DF-X_all 0.057 (failures 0); 0.569 on its 3 deliverable drawings.
  - 51 calls and 133k output tokens per pair. 3 pairs hit the 150-call guard. No infrastructure failure.
- **On the same 30 pairs:** ours 0.692 (30/30, 1.2 calls), LLM-direct 0.651, rules 0.515. EEschematic − ours
  −0.635 [−0.722, −0.539], Holm p < 1e-4; EEschematic is lower on 27 of the 30 pairs.
- On dev probe30 it delivered 2 of 25; test agrees.
- **Every pre-registered test stage is done.** B3's model arms (lane B3m, at c4d5a81c) follow.

## 2026-11-23: B3 run 2, the model arms at c4d5a81c (results/r8/b3_align_run2.md); B3 is complete
- **The 38 as-shipped designs** (reference-free; counts on delivered drawings):

  | arm | deliverable | crossings | bends | calls |
  |---|---|---|---|---|
  | ours | 38/38 | 0.32 | 7.7 | 1.3 |
  | LLM-direct | 38/38 | 0.45 | 10.6 | 1.3 |
  | AMSchem 3-stage | 38/38 | 3.05 | 13.4 | 6.7 |
  | Direct-IR | 35 | | | |
  | Direct-IR + few-shot | 35 | | | |
  | rules | 34 | 1.9 | 22 | |
  | prior | 34 | 1.6 | 21 | |
  | ELK | 28 | | | |
  | VB planner | 27 | | | |
  | AC shelf | 28 | | | |
  | Weave | 35 | 271 | 93 | |

  - The hierarchical designs: every model arm 15/15, rules / prior 11/15, ELK 7, VB planner 6, AC shelf 5, Weave 12.
- **The method on its 48 pairs** (the 38 + the 10 flattened views up to 156 devices): 48/48 deliverable.
  - It includes the nested bus-bit VCO designs: the model's own repaired file passes where the engine fails.
  - It includes the flattened 63-device powertrain: the draft's pinned slots make the placement feasible.
  - It includes the flattened 156-device test_vga, from the first draft.
  - Cost: 11 minutes per design on average, up to 97 minutes above 63 devices.
- **Excluded as registered:** mimo_bulk (978 devices). No arm delivers it hierarchical; flattened, only ELK and AC
  shelf do. Our engine runs out of memory.
- Every registered experiment of round 8 is done, except the human study (raters).

## 2026-11-23: E7, run-to-run variance (results/r8/e7_variance.md)
- **Spread.** Two live repeats of the method and of LLM-direct on test_e7_50, against the main run. The per-pair SD
  of DF-X is 0.050 for ours and 0.062 for LLM-direct; the SD of the run mean is 0.012 and 0.013.
- **Ours − LLM-direct per run:** +0.057, −0.002, +0.022.
- **On the three-run average:** +0.026 [+0.006, +0.047], Wilcoxon p 0.033. It agrees with the 573-pair test
  (+0.030).
- On 50 pairs one run can flip the sign; the 573-pair result is robust to the variance measured here.
