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
