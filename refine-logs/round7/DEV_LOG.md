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
