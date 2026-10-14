# Method proposal A — LLM-guided verified search (round 3)

Date: 2026-10-14 (night). Author: method designer A. Status: proposal for the lead; nothing committed, nothing in
`dev/` touched. Governing documents: `ROUND3_DECISIONS.md` (wins), `ROUND3_PLAN.md`, `round3/I3–I6_design.md`.

All probes are on **development data only** (AG-dev, ALIGN, LTspice), on the round-2 engine with rule L1 emulated
(`islands=False`, labels routing-only), the published solver environment (`N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0
N2S_CPSAT_DET=1`) and **zero LLM calls**: Sonnet-5 planner replies were read from the response cache by key (hit rate
AG-dev 90/90, XL 17/17, ALIGN 33/34, LTspice 54/54), and the run's ledger file stayed absent. Server workspace:
`/media/lenovo/data2/netlist2schematic/r3/methodA/` (920 KB). Probe wall time ≈ 1.5 h at load average 60–140.

---------------------------------------------------------------------------------------------------------------------

## 0. Summary

1. **The task as specified does not survive the probes in its round-2 form.** I tested the brief's hypothesis — "LLM
   semantic priors (global/bias nets, label candidates, input pair, stages) guide a verified search and beat the
   strongest zero-LLM controls on X and X + Lw" — on the cached Sonnet intents:
   - **LLM label priors carry no information under J = X + Lw.** At a fixed placement a single label lowers J for
     10.2% of the nets the LLM proposed and for 11.4% of the nets it did not (AG-dev, 1,045 nets). Ordering a label
     search by the LLM's set is worse than ordering it by congestion at every budget (k = 1: −0.42 vs −0.61). The
     LLM's own label set applied as-is costs +3.63 [+2.53, +4.75] in J.
   - **LLM structural hints used as CP-SAT soft terms make placements worse.** A single placement with the LLM's
     symmetry pairs (+2.13 [+0.60, +3.70]), blocks + pairs (+1.24) or full rows/cols sketch (+2.33 [+1.00, +3.87])
     loses to a rule placement at the same seed (AG-dev, 90). If two of four seeds are replaced by LLM-hinted
     placements, the best of the pool gets worse: +0.31 to +0.42 crossings.
   - The damage comes mostly from the LLM's **extra symmetry pairs** (AG-dev M: 5.2 per circuit vs 2.5 recognizer
     pairs). On the round-2 rules engine, *removing* symmetry already lowers crossings by 1.4 (`C3_abl_nosym`,
     n = 45).
2. **Three things the probes say do work.** They define the design.
   - **(a) Zero-LLM search moves are where X + Lw is won.**
     - A route-only, symmetry-preserving placement-move local search (swap / flip / mirror, ≤ 30 evaluations, no
       CP-SAT): −2.70 [−3.70, −1.80] J from one placement (AG-dev M, 25/30 improved). That equals best-of-4 seeds at
       about a third of the cost.
     - A label search under J at a fixed placement (rule L1): −1.31 [−2.02, −0.76] (L tier −2.97 [−4.80, −1.57]).
       Labels pay at weight 1 only where congestion is high.
   - **(b) LLM blocks / order without LLM pairs are not harmful, and they add diversity that seeds cannot.**
     - Seeds saturate: seed 1 reproduces seed 0's placement in 28/30 S, 9/30 M and 17/30 ALIGN circuits.
     - AG-dev M: LLM blocks as two extra arms −0.57 [−1.13, −0.13]; the crude zero-LLM structural arm gave −0.17 on
       the M circuits where it applies. At a matched budget the LLM arms give −0.37 [−1.00, +0.17].
     - ALIGN: high variance with large wins, e.g. switched-capacitor filter 46 → 20 crossings with LLM pairs, and the
       double-tail sense amplifier 10 → 4 with the LLM sketch. The 12-arm pool beats 4 seeds by −1.61 [−4.09, −0.17].
   - **(c) LLM semantics raise designer agreement.** Against the 54 human LTspice drawings, the LLM's input/output
     sides alone (no other hint) raise Kendall τ-b by +0.115 [+0.057, +0.177] (26 better / 6 worse, τ_x 0.32 → 0.55)
     at ΔX = +0.11 [−0.06, +0.31]. Blocks + order give +0.131 [+0.048, +0.220] at ΔX = +0.59.
3. **Proposal: ANCHOR-S, "the LLM proposes, the verified search disposes"** (§3).
   - One LLM call edits the zero-LLM I6 hypothesis: stages, order, main path, input/output sides, and pair
     confirmations within the recognizer's candidates. The output is a *hypothesis*, never a constraint.
   - A verified anytime search does the rest:
     - a placement portfolio over {seeds, I6 hypothesis, LLM hypotheses};
     - placement-move local search, with an optional LLM repair-move operator (second call);
     - label search under J with label weight 1 on `g_free`;
     - selection by the frozen score, then a tie-break by agreement with the semantic order.
   - The LLM no longer picks labels, never adds symmetry pairs, and never writes rows/cols.
   - The decisive control is the **Z-twin**: the identical search with every LLM hypothesis replaced by a zero-LLM one,
     with the LLM's latency converted into extra evaluations.
4. **Expected effects (§7; honest).**
   - The zero-LLM search core should lower X + Lw against Rules-BoN by ≈ 1–2 (M) and 2–4 (L) per circuit.
   - The LLM's *designer-agreement* advantage over the Z-twin is likely: τ-b +0.08 to +0.15 on human-drawn sets, at
     |ΔX + Lw| ≤ 0.3.
   - Its *X / X + Lw* advantage over the Z-twin is **not established**: expected 0 to −0.4 on AG, possibly −0.3 to
     −0.8 on real designs, with high variance. On NSX-v1 (n ≈ 48) the chance of a one-sided win on X + Lw is perhaps
     30–45%.
   - This is the main risk of the user's target, and it is stated now rather than discovered on 11-03.
5. **Every component has a pre-declared acceptance test** on development data by 10-26 (§5.4). The LLM label prior and
   LLM-added pairs are **removed now** on the probe evidence (user rule U3). The LLM repair operator must earn its
   place in development iteration 1 (needs ≈ $5 of calls).
6. **Plan impact:** WP-J +2.5, WP-P +1.0, WP-H +0.75, WP-K +0.75, WP-I/F +0.5 agent-days. No change to the IR or the
   contract. LLM ≈ 2,980 calls / ≈ $33 in total, replacing the round-2 planner budget (cap $75).

---------------------------------------------------------------------------------------------------------------------

## 1. The problem this design has to overcome

### 1.1 What the LLM does today

| Fact | Source |
|---|---|
| The only LLM decision left in round 2 is `label_nets`. Sonnet's set equals the prompt's "bias, clock" rule on 66/90 AG-test circuits; inside the structural convention space it equals the zero-LLM `topo_s` on 80/90 | I3 §5.3–5.4 |
| ANCHOR's 0.37 [0.05, 0.68] crossing advantage over `topo_s` is bought with +1.9 label symbols on channel/feedback/signal nets (34/90 drawings); λ\* = 0.25 [0.14, 0.36] crossings per symbol | I3 §5.3, I4 §2.1 |
| A zero-LLM capped greedy in the method space beats ANCHOR by −0.53 [−1.00, −0.07] crossings at equal Lw | I3 §5.5 |
| **Under X + Lw the round-2 LLM rows are the worst engine rows on every development set** (selected drawings, means). AG-dev: `agent_labels` 8.77, `agent_seeds` 9.27, `agent_plan` 9.11 vs Rules-BoN 6.89. AG-test: 8.88 vs 6.17. ALIGN: 10.61 vs 8.12. LTspice: 1.10 vs 0.35 (human 1.06) | P0a `sum_runs.py` |
| Re-selecting I3's AG-test pools by X + Lw rescues no label selector; all are worse than `none`. ANCHOR's pool +0.78 [+0.42, +1.20]; best pool-aware greedy +0.04 [−0.18, +0.27]; capped greedy +0.17 [−0.07, +0.44]. Unrestricted space: capped greedy beats ANCHOR −0.28 [−0.59, −0.01] | P0b `A_p0.out` |
| Round-2 geometric hints were already worse than seeds (AG-dev X: `agent_plan` 6.90, `agent_seeds` 6.74, Rules-BoN 6.44). The rules-only default beat the LLM plan in round 0 of `agent_vis` on 56/90 AG-dev and 63/90 AG-test circuits | P0a, P6 `A_critic.py` |

### 1.2 Consequences

1. **The LLM cannot be the label picker in an X + Lw headline.**
   - A label pays only where a net's wire crosses more wires than the net has label pins. That is a geometric fact
     of one drawing.
   - A crossing-aware search measures it exactly; a text-only LLM cannot see it (P1).
2. **Placement is expensive, so a prior can matter there.**
   - A label set or a placement move costs one route-and-verify evaluation (median 0.12 / 1.56 / 4.28 s for
     S / M / L). A placement costs one CP-SAT solve (10 det-s, 25–50 s wall under load).
   - Seeds stop producing new placements on S/M circuits. New placements must therefore come from a changed objective
     (a hypothesis) or from moves.
3. **Semantic hints must be tested, not trusted.** The round-2 way of passing them makes drawings worse (P2). In
   ANCHOR-S an LLM fact can only enter the drawing through a candidate that is verified and wins the score against
   zero-LLM candidates in the same pool.

---------------------------------------------------------------------------------------------------------------------

## 2. Probe evidence (development data; zero LLM calls)

Common setup:
- One evaluator per circuit. Placements are cached per (arm, seed), with `islands=False`, so labels affect routing only.
- Verification is the round-2 strict gate through the pitch ladder; every reported drawing passed (`exact` 100%).
- J = X + Lw. Paired means are reported with 95% circuit-bootstrap CIs, and b/w/0 = better/worse/equal.

Arms:
- **R_s** — rules placement at seed s.
- **Z** — zero-LLM signal-flow-depth blocks. This is a crude stand-in for I6's hierarchy; the real twin is
  `build_hierarchy`.
- **LP** — the LLM's symmetry pairs and axis devices only.
- **LS** — LLM blocks + block order + pairs.
- **LF** — the full round-2 hint set (rows, cols, relations, blocks, pairs).
- **LB** — LLM blocks + order, with the recognizer's pairs.
- **LPsel** — the recognizer pairs that the LLM also lists (veto only).
- **LO** — the LLM's inputs/outputs as the placement's port sides.

### P1 — Labels at a fixed placement under J (AG-dev 90; `A_probe.py`, `A_analyze_ag_main_sl.out`, `A_tiers.out`)

| Quantity | Value |
|---|---|
| Greedy over single-net label marginals, accept only if J falls | **−1.31 [−2.02, −0.76]** (30/0/60); S 0.00, M −0.97 [−1.73, −0.40], L **−2.97 [−4.80, −1.57]** |
| Nets chosen | 0.46 per circuit: 22 `chan`, 8 `fb`, 10 `gate_ext`, 1 `bias_ref` |
| LLM raw label set applied as-is | +3.63 [+2.53, +4.75] (7/51/15) |
| `topo_s` (all of conv_s) applied as-is | +4.55 [+3.08, +6.03] |
| Single nets that lower J | 116/1045. LLM-proposed: **26/254 (10.2%)**, others 90/791 (11.4%). Mean ΔJ: LLM +0.95, others +1.41 |
| Gain rate by role | `gate_ext` 21/80, `fb` 20/133, `chan` 70/610, `bias_ref` 4/214, `sig_in` 1/8 |
| Anytime (mean best single ΔJ in the first k nets), k = 1 / 3 / 8 | congestion −0.61 / −0.89 / −1.11 · LLM-first-by-congestion −0.42 / −0.67 / −1.02 · structure-first −0.12 / −0.28 / −0.82 · congestion with LLM tie-break −0.61 / −0.92 / −1.11 · oracle −1.13 |
| ALIGN (n = 29) | greedy −0.79 [−2.00, −0.03]; LLM-proposed nets 1/43 gainful vs 16/191 |

Reading:
- Labels at weight 1 still help, but only on L-tier circuits and mostly on driven nets.
- The LLM's label proposals add nothing to congestion ordering.
- **Decision: the LLM label prior is removed.**

### P2 — Placement hints at seed-matched and budget-matched comparisons (AG-dev 90, ALIGN 30; `A_analyze_*.out`)

| Comparison (unlabelled J) | AG-dev 90 | ALIGN ≤ 45 dev (30) |
|---|---|---|
| R1 vs R0 (same placement) | −0.90 [−2.00, −0.02] (38/90 identical) | +0.27 (17/30 identical) |
| LP0 vs R0 | **+2.13 [+0.60, +3.70]** (13/37/40) | −0.13 [−1.63, +1.17] |
| LS0 vs R0 | +1.24 [+0.24, +2.34] | +1.53 [+0.13, +3.43] |
| LF0 vs R0 | +2.33 [+1.00, +3.87] | +1.57 [−0.17, +3.77] |
| Z0 vs R0 | +1.07 [−0.25, +2.75] (n = 40) | +0.57 [+0.04, +1.13] (n = 23) |
| **Matched 4 placements** vs R0–R3: R0,R1 + LS0,LS1 | +0.31 [+0.04, +0.63] (L +1.03, M −0.10) | +0.20 [0.00, +0.53] |
| R0,R1 + LF0,LF1 | +0.42 [+0.14, +0.72] | +0.03 [−0.50, +0.50] |
| R0,R1 + LP0,LP1 | +0.42 [−0.06, +0.89] | **−0.77 [−2.60, +0.37]** |
| R0,R1 + Z0,Z1 | +0.30 [−0.30, +1.05] (n = 40) | −0.04 [−0.22, +0.13] |
| **Extra arms** (6 vs 4): R0–R3 + LS0,LS1 | −0.16 [−0.27, −0.07] (10/0) | 0.00 |
| R0–R3 + LF0,LF1 | −0.13 [−0.26, −0.04] | −0.20 [−0.60, 0.00] |
| R0–R3 + Z0,Z1 | −0.28 [−0.55, −0.07] (n = 40) | −0.13 [−0.26, 0.00] |
| (a 4th seed: R0–R2 → R0–R3) | −0.14 [−0.26, −0.06] | 0.00 |
| 12-arm pool vs R0–R3 | −0.72 [−1.55, −0.20] (n = 40) | **−1.61 [−4.09, −0.17]** (7/0, n = 23) |
| Arms attaining the 12-pool optimum (ties count) | R 111, LS 47, LP 38, LF 35, Z 27 | R 58, LF 28, LP 28, LS 26, Z 20 |

Named ALIGN cases (crossings, R0–R3 → LLM arms):

| Circuit | Rules seeds | LLM arms |
|---|---|---|
| `al_switched_capacitor_filter` | 46–55 | **LP 29 / 20** |
| `al_double_tail_sense_amplifier` | 10–15 | **LF 4 / 4** |
| `al_telescopic_ota_with_bias` (the opposite case) | 5–6 | 16–30 |

### P2b — Which part of the hint hurts (AG-dev M, n = 30; `A_analyze23.out`)

| Arm | vs same seed | Matched pool (R0,R1 + arm×2) vs R0–R3 | Extra arms (R0–R3 + arm×2) |
|---|---|---|---|
| **LB** (LLM blocks + order, recognizer pairs) | s0 −0.60 [−1.90, +0.63] (14/11/5); s1 +0.40 [−0.97, +1.70] | −0.37 [−1.00, +0.17] (6/4) | **−0.57 [−1.13, −0.13]** (6/0) |
| LPsel (recognizer pairs the LLM confirms) | 0.00 / +0.30 | +0.57 [+0.17, +1.00] (it mostly duplicates R) | −0.03 |
| LO (LLM port sides) | −0.17 / −0.03 | +0.57 [+0.17, +1.03] (duplicates R: AG names already give the sides) | — |

Mean pairs per circuit: recognizer 2.47, LLM 5.2, both 2.13. **Decision: LLM-added pairs are removed.** The LLM may
confirm or veto recognizer candidates; that is X-neutral, and its value must show in mirrored-pair F1. **LLM blocks
and order stay as portfolio arms.**

### P3/P4 — Designer agreement (LTspice human drawings; `A_p3.out`, `A_analyze_lt.out`)

Saved drawings (n = 45), τ-b mean of axes:

| Rules-BoN | `agent_vis` (full LLM intent) | `agent_labels` | ELK | Weave |
|---|---|---|---|---|
| 0.473 | 0.482 (τ_y +0.07 paired, 12/4) | 0.463 | 0.125 | 0.170 |

Probe (n = 54, median 6.5 devices; seed-0 arms vs R0):

| Arm | Δτ-b [95% CI] (better/worse) | ΔX | τ_x |
|---|---|---|---|
| R0 | — | — | 0.315 |
| LO0 | **+0.115 [+0.057, +0.177]** (26/6) | +0.11 [−0.06, +0.31] | 0.552 |
| LS0 | +0.131 [+0.048, +0.220] (26/12) | +0.59 [+0.06, +1.28] | 0.596 |
| LF0 | +0.084 [−0.028, +0.196] | +0.11 | 0.620 |
| LP0 | +0.005 | +0.28 | — |
| Z0 | n = 5 only (crude Z needs an input) | — | — |

Selected by X + Lw, R0–R3 gives τ 0.430 at X + Lw 0.30, and R0,R1 + LO0,LO1 gives τ 0.463 at 0.46. Selection on J
alone discards most of the agreement gain, hence the tie-break in §3.2.

### P5 — Zero-LLM placement-move local search (AG-dev M, n = 30; `A_probe3.py`)

| Budget (evaluations, no CP-SAT) | 4 | 8 | 15 | 30 |
|---|---|---|---|---|
| ΔJ from R0 | −1.30 [−1.97, −0.77] | −1.90 [−2.73, −1.20] | −2.17 [−3.00, −1.43] | **−2.70 [−3.70, −1.80]** (25/30) |

- For reference, best-of-4 seeds vs R0 is −2.23 [−3.40, −1.20]. Move search (1 placement + ≤ 30 evaluations, 24.4
  used) vs best-of-4 seeds: −0.47 [−1.23, +0.37].
- 2.27 accepted moves per circuit, about 9% of evaluations.

### P6 — The round-2 LLM critic as a repair operator (saved logs)

- AG-dev: 40/180 critic rounds accepted (22%). AG-test: 32/180. ALIGN: 6/66.
- Critic candidates were on average +0.77 crossings worse than the best round-0 candidate (better / worse / same
  49 / 70 / 61).
- That critic rewrote the whole intent and re-placed from scratch. The move-based repair of §3.3 is untested, and is
  gated (§5.4).

---------------------------------------------------------------------------------------------------------------------

## 3. Method: ANCHOR-S — semantic hypotheses, verified anytime search

### 3.1 Principle

*The LLM proposes, the verified search disposes.*
- Every LLM output is a hypothesis: a stage, an order, an input/output side, a pair confirmation, or a repair move.
- It reaches the drawing only through a candidate that passes the plan's `verified` gate on the emitted file **and**
  wins the frozen score against the zero-LLM candidates of the same pool.
- The LLM never writes geometry, never chooses labels, never adds symmetry, and never relaxes a check.
- Zero-LLM candidates sit in every pool, so a wrong hypothesis costs only the budget it consumed.

### 3.2 Selection score (one for every arm; labels never cheaper than crossings)

```
J(d)    = X(d) + 1.0 · Lw(d)                                              # headline objective
sel(d)  = J(d) + 0.2·bends + 0.001·wirelength + 5·hard + 10·(1 − conv)    if verified(d) else +∞
choose  = argmin over the pool of (sel(d), −agree(d, order*), evals)      # lexicographic
```

- `sel` is the published `agent.score` with I4's opt-in parameters `label_weight=1.0, label_basis='Lw'`. Legacy rows
  keep 0.3 (I4 decision (a)). No weight is tuned on any set.
- `agree(d, order*)` is the Kendall τ between the drawing's left-to-right device order and the semantic main-path
  order `order*`. In ANCHOR-S `order*` is the LLM's order; in the Z-twin it is I6's signal-flow order.
- `agree` only breaks exact ties of `sel`, so it can never buy a crossing. It is an internal proxy; the outcome τ-b
  against designer drawings is never visible to the method.

### 3.3 Algorithm

```
ANCHOR_S(c, B = Budget(P=4, E, Q)):                  # P CP-SAT placements, E route-only evaluations, Q LLM calls
  st, roles, H ← recognize_r3(c), roles(c), build_hierarchy(c)       # I6, zero-LLM
  h_Z          ← struct_hypothesis(H, st)                             # stages, order, main path, port sides, pairs
  h_L, alts    ← validate(LLM_edit(c, h_Z)) if Q ≥ 1 else (None, [])  # call 1: confirm / correct / re-order h_Z
  arms ← [R(seed 0), R(seed 1), h_Z, h_L]                             # matched P = 4; h_L absent ⇒ R(seed 2)
  pool ← {}
  for arm in arms:                                                    # fixed a-priori order; all verified
      pl ← place(c, prior=compile(arm), seed)                         # WP-P compiler; cache key (prior hash, seed)
      pool[arm] ← (pl, route_verify(pl, S=∅))
  # optional (decided on dev, §5.4): successive halving – screen up to 6 arms incl. alts at 2 det-s each,
  # then full 10-det-s solves for the best 2 (≤ 32 det-s ≤ 4 × 10 det-s)
  for (pl, d) in top_k(pool, k=2):                                    # move stage, E_move evaluations
      M ← zero_llm_moves(pl, crossing_report(d))                      # swap / flip / mirror by crossing participation
      if Q ≥ 2: M ← LLM_repair(c, pl, crossing_report(d)) ⊕ M         # call 2: ≤ 8 moves, same move language
      pool ∪= first_improvement(pl, M, budget=E_move/2, score=sel)    # every candidate verified
  for (pl, d) in top_k(pool, k=2):                                    # label stage under rule L1, E_lab evaluations
      S ← greedy_J(pl, order=congestion(d), space=label_space(c,'g_free'), budget=E_lab/2)
      pool ∪= realize(pl, labels=S)
  return choose(pool)
```

Rules that bind the algorithm:
- **One compiler.** `compile(h)` is the same function for LLM and zero-LLM hypotheses (WP-P):
  - stages → block compactness, or I6 FC/H contiguity once WP-P lands it;
  - order → block precedence; main path → left-to-right precedence of main-path devices;
  - port sides → `ports_in/out` of the objective;
  - confirmed pairs → one-partner symmetry (hard only for I6-accepted pairs);
  - nets the hypothesis marks global (bias/reference/clock) → HPWL weight 0.

  The *source* of the facts is the only difference between an LLM arm and its zero-LLM twin.
- **What the LLM may not do** (P1, P2, P2b):
  - no `label_nets`;
  - no `rows`/`cols`/`relations`;
  - no pair outside the recognizer's candidate set;
  - no rail decision. I6's R0–R3 decide rails; an LLM rail fact is logged as a diagnostic only.
- **`LLM_repair`** (call 2, optional component).
  - Input: the best verified drawing as a text grid (rows top to bottom, devices left to right, gate side), plus the
    crossing report computed in code (`metrics.problem_report`).
  - Output: ≤ 8 moves in the zero-LLM move language (`swap a b`, `flip a`, `mirror a b`, `block_left_of B C`).
  - Moves are applied to the existing placement and re-routed: no CP-SAT, no free-form intent. Illegal moves are
    dropped.
  - It replaces round 2's whole-intent critic (P6).
- **Budgets.**
  - E = E_move + E_lab. The default is E = 40 + E_cap(tier), with E_cap = 77 / 15 / 8 for S / M / L from I3 §6.6.
  - XL: labels pruned to the 12 most congested nets, as in I3 §6.6.
  - Q ≤ 2. Latency is recorded per call and converted for the controls (§5.2).
- **Determinism.** Every stage is deterministic given (circuit, seeds, cached LLM replies).
  - Replays use `N2S_LLM_OFFLINE=1`, which raises `CacheMiss`.
  - The LLM's sample ids are part of the pre-registration (I8: NSX ids {0, 1, 2}).

### 3.4 Why this can beat the strongest zero-LLM controls — and where it cannot

The LLM has no information about crossings, so it cannot win by picking labels (P1). It can only win where the
search is blind and semantics are informative:

1. **Placement diversity where seeds saturate.**
   - CP-SAT returns the same placement for different seeds on 28/30 S, 9/30 M and 17/30 ALIGN circuits.
   - An LLM hypothesis moves the objective to a region seeds never reach. LB as extra arms gives −0.57 on AG-dev M;
     LLM arms give the ALIGN wins of P2.
   - The Z-twin gets the same chance with I6's hypothesis, so the LLM wins only where its semantics differ from
     structure *and* lead to fewer crossings. On AG-dev M, LB as extra arms gave −0.57 vs −0.17 for the crude Z (Z
     applies to fewer circuits, so the denominators differ); the comparison with I6's real hierarchy is untested.
2. **A better tie-break and better sides.**
   - Designers order devices along the signal path. The LLM knows that path where names do not reveal it: LTspice
     node names such as `N001` leave the rule engine without port sides.
   - Measured: τ-b +0.115 at no significant X cost (P4).
3. **Repair moves** (unproven). Whether an LLM proposes better moves per evaluation than crossing-participation
   ordering is an open empirical question. The zero-LLM baseline accepts 9% of moves (P5).

---------------------------------------------------------------------------------------------------------------------

## 4. Integration with the plan (IR §2.2, contract §2.4, work packages §3)

### 4.1 Data model (derived analysis objects; no change to `Circuit` or to the contract)

```python
# n2s/hypotheses.py  (new, WP-J; imported by WP-P and WP-H, never by the verifier)
@dataclass(frozen=True)
class StageFact:   devices: tuple[str, ...]; role: str        # input | load | gain | output | bias | cmfb | comp | other
                   order: int | None; conf: float              # position on the main signal path, 0 = leftmost
@dataclass(frozen=True)
class PairFact:    a: str; b: str; kind: str; verdict: str    # verdict: confirm | veto (recognizer candidates only)
                   conf: float
@dataclass(frozen=True)
class Hypothesis:  stages: tuple[StageFact, ...]; pairs: tuple[PairFact, ...]
                   main_path: tuple[str, ...]; ports_in: tuple[str, ...]; ports_out: tuple[str, ...]
                   global_nets: tuple[str, ...]                # HPWL weight 0; never labels
                   source: str                                 # 'struct' | 'llm' ; rank: int ; conf: float
@dataclass
class Facts:       hyps: list[Hypothesis]; key: str            # (circuit hash, RoleMap.key, prompt sha, sample id)
                   llm_calls: int; llm_in: int; llm_out: int; llm_latency_s: float
```

- **Validation.** Unknown names are dropped. Stages must partition the devices, else I6's stage is kept. One-partner
  is enforced. `conf < 0.5` facts become alternatives.
- **Name hygiene (I8).** The prompt sees the C-raw view (`prompt_netlist`, opaque cell name, no title) and the frozen
  legacy hint block (I6 `recognize_legacy`). Facts map back through `NameMap`.
- **Contract: unchanged.** The gate is the plan's `verified` through `binding.verify_file`, and the ladder is the
  certificate ladder of WP-G. Hypotheses change soft terms and the routing label set only, so the contract needs no
  new part.

### 4.2 Work packages that change

| WP | Change | Agent-days |
|---|---|---|
| **WP-J** | `prompt_v3` (§9) + `Facts` validation; `search.py`: `Budget(P, E, Q)` with latency conversion, `Portfolio` (fixed order; optional successive halving), `MoveSearch` (zero-LLM moves + `LLM_repair`), `greedy_J`; methods `anchor_s`, `anchor_s_z` (Z-twin), ablation flags A1–A8; offline replay of v3 replies | +2.5 |
| **WP-P** | `place(c, st, prior=Hypothesis)`: the compiler of §3.3; placement cache keyed by prior hash; `apply_move(pl, move)` for route-only moves (swap / flip / mirror / block shift, symmetry-preserving) | +1.0 |
| **WP-H** | `struct_hypothesis(H, st)` and up to 2 alternatives from the recorded smallest-margin choices — the zero-LLM twin in the same `Hypothesis` type | +0.75 |
| **WP-K** | runner methods `anchor_s`, `anchor_s_z`, `rules_bon_P`, `labels_J_*`; schema fields `prior_source`, `arm`, `n_place`, `n_eval`, `llm_calls`, `J`, `agree`; `analyze_A.py` (ablation matrix, anytime curves) | +0.75 |
| **WP-I** | C-raw prompt views for AG-dev / ALIGN / LTspice / NSX-dev development calls | +0.25 |
| **WP-F** | the factorial gains one block, Prior ∈ {none, struct, llm}, next to Labels and Search K | +0.25 |
| WP-A/B/C/D/E/G/V/L/M | none (WP-M: one method paragraph) | — |

- Hooks merge by 10-23 (WP-J's date). The Z-twin needs no LLM, so it lands first and doubles as the fallback search
  core.
- **Method B** (LLM partition + block-wise placement, `r3/methodB/`) plugs in as a `compile` back-end: its block-wise
  H placer receives the same `Hypothesis`. A and B are complementary, not competing.

### 4.3 What the plan's label machinery becomes

- The LLM no longer owns labels. I3's N/S/T/T′/I decision is answered for the *round-2 label picker*
  (`agent_labels_r2`, an analysis row). Its pilot already predicts T or I; P1 adds that the LLM's label set carries
  no information at weight 1.
- Families P/N/B/H stay, re-targeted to J, as the label-stage controls of §5.3.
- C\* stays the plan's label control; the headline method control becomes the Z-twin.

---------------------------------------------------------------------------------------------------------------------

## 5. Outcomes, controls, ablations and acceptance criteria

### 5.1 Primary outcomes (fixed before the freeze; ROUND3_DECISIONS §2)

All are per circuit, on the selected drawing:
- **X**;
- **X + Lw** (headline);
- bends;
- designer agreement: Kendall τ-b against designer drawings (LTspice dev, NSX); mirrored-pair F1 against designer
  drawings and ALIGN `.const.json` once WP-I mirrors ALIGN-public;
- `verified` rate (ITT; a circuit without a verified candidate ranks worst);
- runtime: det-s, evaluations, LLM calls and recorded latency; single-job timings only.

Secondary: V_s, `lookups_io`, `fb_broken`, area. These matter because P1's label gains sit on driven nets.

### 5.2 Budget matching (applies to every row of §5.3)

- **Matched label space:** `label_space(c, 'g_free')` for every arm.
- **Matched placement model:** one CP-SAT family; hypotheses only change soft terms.
- **Matched budget.** A zero-LLM row gets the same P and E, plus the LLM's recorded latency converted with I3's
  formula, ΔE = ⌊ℓ_LLM(tier) / t̃_eval(tier)⌋ evaluations (S 73, M 11, L 4 with today's constants).
  - The alternative conversion ΔP = ⌊ℓ / t̃_place⌋ placements is also reported; the stronger control is the headline.
- Common placements wherever possible (shared cache), three placement seed blocks {0, 1000, 2000}, the circuit as the
  unit.

### 5.3 Control and ablation matrix

| Row | What it is | LLM calls | Budget | Question |
|---|---|---|---|---|
| **ANCHOR-S** | §3.3 | 1–2 | (4, E, Q) | — |
| **Z-twin** | identical search, every LLM hypothesis → zero-LLM (I6 hypothesis + alternatives), zero-LLM moves only, tie-break by I6 order | 0 | (4, E + ΔE) | **is the LLM needed?** (headline control) |
| Rules-BoN-P | seeds only, no moves, no labels | 0 | (4 + ΔP) | placement search alone |
| Seeds + greedy_J | seeds + congestion label greedy under J | 0 | (4, E + ΔE) | label search alone |
| greedy_all_cap_J / beam3_J / LS_J | I3's strongest label searches, re-targeted to J | 0 | E_cap / (4, E + ΔE) | strongest label controls |
| C\* | I3 Family P member (chosen 10-30 on AG-dev) | 0 | ANCHOR pool | the plan's label control |
| ANCHOR-r2 | round-2 `agent_labels`, replayed | 1 | (3, 4, 1) | continuity (§1) |
| A1 −LLM hypothesis | `h_L` → R(seed 2) | 0–1 | same | placement-prior effect |
| A2 −LLM repair | repair moves → zero-LLM moves | 1 | same | repair effect |
| A3 −semantic tie-break | `agree` removed from `choose` | 1–2 | same | tie-break effect (τ-b) |
| A4 −structural hypothesis | `h_Z` → R(seed 2) | 1–2 | same | does the LLM only add on top of I6? |
| A5 −move search | E_move → labels | 1–2 | same | move effect |
| A6 −label search | S = ∅ (E_lab → moves) | 1–2 | same | label effect under J |
| A7 −gate | select without `verified` | 1–2 | same | gate effect (verified rate, silent faults) |
| A8 round-2 hints | LLM pairs + rows/cols as in round 2 | 1 | same | why hypotheses are restricted (replicates P2) |

### 5.4 Acceptance per component (user rule U3; decided on development data by 10-26)

A component stays only if removing it makes its target outcome **worse** on pooled development data (AG-dev S–L +
ALIGN ≤ 45 + LTspice core for τ-b; three seed blocks), with the 95% circuit-bootstrap CI of (ablation − ANCHOR-S)
excluding 0 in that direction:

| Component | Target | Keep if | Else |
|---|---|---|---|
| LLM hypothesis (A1) | X + Lw **or** τ-b | X + Lw: CI > 0; or τ-b: CI < 0 (τ drops) with X + Lw within +0.27 (I3's δ_X) | one redesign (prompt v3b); then removed |
| LLM repair (A2) | X + Lw at matched E | CI > 0 | removed (Q = 1) |
| Semantic tie-break (A3) | τ-b | CI < 0 (τ drops without it) | removed |
| Structural hypothesis (A4) | X + Lw | CI > 0 | removed |
| Move search (A5) | X + Lw | CI > 0 (P5 predicts yes) | removed |
| Label search (A6) | X + Lw | CI > 0 (P1 predicts yes on M/L) | removed; labels only from the ladder fallback |
| Gate (A7) | verified rate | lower without it | kept by contract; reported |

**The LLM as a whole** is credited only if ANCHOR-S − Z-twin < 0 on X + Lw (upper CI bound < 0) or, with X + Lw
non-inferior at δ = 0.27, > 0 on τ-b. The pre-registered confirmatory hypotheses for NSX-v1 are:
- **H-A1:** X + Lw, ANCHOR-S < Z-twin (one-sided α = 0.05, author-clustered sign-flip);
- **H-A2:** τ-b, ANCHOR-S > Z-twin (one-sided; only on cells with an accepted designer drawing);
- Holm over the two.

AG-test is reported once as a secondary set. The I3 / I8 / I5 hypotheses stay as registered.

---------------------------------------------------------------------------------------------------------------------

## 6. Development iteration protocol (before the 10-28 freeze)

Integrity (ROUND3_DECISIONS §2): development sets only, at most three prompt versions, every arm reported (including
losers), and nothing tuned on NSX-v1 or AG-test.

| Set | Role |
|---|---|
| AG-dev S–L 90 + XL 17 | prompt iterations, budgets, every ablation decision |
| ALIGN ≤ 45 (30) | real-design check; LLM arms' variance (P2). Title-free C-raw needs new calls |
| LTspice core 46 | τ-b against human drawings (P4) |
| NSX-dev-B (after the 10-17 split) | C-raw robustness on open-PDK naming; τ-b on development drawings |
| AG-test, NSX-v1 | **not used for any A decision** |

| Date | Step | Gate / output |
|---|---|---|
| 10-15 | `struct_hypothesis` + compiler + `apply_move` + `greedy_J` on the round-2 engine (flags) | unit tests: deterministic compile, one-partner, moves keep symmetry |
| 10-16 | Z-twin end to end on AG-dev + ALIGN (no calls); replay arm built from the cached round-2 intents restricted to v3 fields (LB + LO + confirmed pairs) | first ablation matrix A4–A6; replay estimate of A1 |
| 10-17 | prompt v3a: call 1 on AG-dev 107 + ALIGN 30 + LTspice 46 (≈ $2.5); call 2 on the same (≈ $1.7) | validity ≥ 95%; one-partner violations 0 after validation |
| 10-18 → 10-19 | iteration 1: full matrix, 3 seed blocks | A1, A2, A3 effects with CIs |
| 10-20 | prompt v3b (fix the failure classes of v3a); NSX-dev-B calls | — |
| 10-21 → 10-22 | iteration 2; successive-halving option tested (screen at 2 det-s) | keep only if better than the fixed order at equal det-s |
| 10-23 | hooks merged into WP-J/WP-P (plan date) | — |
| 10-24 | iteration 3 on the r3 engine (L1, `g_free`, binding gate); last prompt change | final matrix |
| 10-25 → 10-26 | **component decisions** by §5.4; decision log committed before NSX unseal | `refine-logs/round3/A_component_decisions.md` |
| 10-27 | integrated green (plan amendment 6) | — |
| **10-28** | `v3-method-freeze`: prompt v3 text and sha, budgets, move language, score, tie-break | pre-registration addendum H-A1/H-A2 |

Development LLM spend is capped at $25.

---------------------------------------------------------------------------------------------------------------------

## 7. Expected effect sizes (from the probes; per circuit; development)

| Contrast | Expected | Basis |
|---|---|---|
| Move search on top of the portfolio (A5) | X + Lw −1.0 to −2.5 (M), −2 to −4 (L) | P5: −2.70 from one placement, −0.47 vs best-of-4 seeds; L untested |
| Label search under J (A6) | 0 (S), −0.5 to −1.0 (M), −1.5 to −3.0 (L); smaller after moves | P1: M −0.97, L −2.97 at R0 |
| ANCHOR-S vs Rules-BoN (4 seeds) | X + Lw ≈ −1 to −2 (M), −2 to −4 (L) | P1 + P5; not tested jointly (gains are not additive) |
| ANCHOR-S vs ANCHOR-r2 | X + Lw ≈ −3 to −5 (AG-dev mean 8.77 → ≈ 4–5) | P0a + above |
| **LLM hypothesis (A1)**, X + Lw | 0 to −0.4 on AG; −0.3 to −0.8 on ALIGN-like real designs, high variance | P2/P2b: LB extra arms −0.57 (M), matched −0.37 n.s.; ALIGN 12-pool −1.61 |
| **LLM hypothesis + tie-break (A1 + A3)**, τ-b | +0.08 to +0.15 | P4: LO +0.115 [+0.057, +0.177], LS +0.131; diluted by selection on J (P4 pools) |
| LLM repair (A2) | unknown; must beat 9% acceptance per evaluation plus ≈ 10 s latency | P5, P6 |
| Z-twin vs ANCHOR-S on verified rate | 0 (same gate) | contract |

**Power for NSX-v1.**
- The per-circuit SD of the paired X + Lw difference between arms is ≈ 1.5–2.5 (P2; I3 §7.3: 1.5). With n ≈ 48 the
  SE is ≈ 0.25–0.35.
- An LLM X + Lw effect of −0.3 to −0.5 is therefore detected with probability ≈ 30–45%. **H-A1 is the risky
  hypothesis.**
- τ-b (+0.1, SD ≈ 0.2 from P4) gives power ≈ 0.9 if ≥ 30 NSX cells have accepted drawings. **H-A2 is the likely
  LLM win.**

---------------------------------------------------------------------------------------------------------------------

## 8. Risks and fallback

| # | Risk | Evidence | Mitigation | Fallback |
|---|---|---|---|---|
| 1 | LLM hypotheses tie or lose to the Z-twin on X + Lw | P2: round-2 hints lose; LB / LLM arms are high-variance | restricted hypotheses (no pairs, no sketch), portfolio arms only, successive halving option, prompt that *edits* I6's hypothesis | keep the LLM if it passes the τ-b route of §5.4 (scope the claim to designer agreement); else see terminal fallback |
| 2 | LLM repair is no better than zero-LLM moves | P6: whole-intent critic weak; P5 baseline strong | move language + crossing report; 2 prompt versions | removed (Q = 1) |
| 3 | Label gains sit on signal/feedback nets (V_s ↑) | P1: 30/41 chosen nets are `chan`/`fb` | report V_s, `lookups_io`, `fb_broken` next to X + Lw; weight 1 already prices a symbol as a crossing | if the lead rules V_s unacceptable: label space `conv_s` + ladder fallback, and the lost X + Lw is reported |
| 4 | Z-twin is weaker than I6's real hierarchy (my Z was crude) | Z applies to 40/90 AG-dev, 5/54 LTspice | the twin uses I6 `build_hierarchy` from WP-H, not the probe's Z | — |
| 5 | Budget conversion challenged | I3 E_cap formula exists | both conversions reported; the stronger control is the headline | — |
| 6 | Seed saturation differs on the r3 engine (L1, `canonical_order`) | P2 used the round-2 model | re-measure on 10-24 | — |
| 7 | C-raw / C-anon remove the LLM's cue | I8: the round-2 LLM was silenced on anon | v3 is C-raw from the first call; I8's activity check on C-anon | scope to named netlists (I3 §7.6) |
| 8 | Load and integration (+5.5 agent-days) | load 60–140 during probes | det-s / evaluation counts as budget units; Z-twin first | ship the Z-twin search core; LLM arms as registered rows |

**Terminal fallback** (if no LLM component passes §5.4 by 10-26):
- ROUND3_DECISIONS §2 forbids decorative components and tuning on confirmatory data.
- So the method freezes with the components that passed. The search core alone already beats every round-2 row
  under X + Lw by the margins of §7.
- The LLM rows are frozen as pre-registered arms, NSX-v1 runs once, and the paper reports A1/A2/A3 as measured.
- This is the only fallback compatible with the integrity rules; the job before 10-26 is to make it unnecessary.
- The probes say the τ-b route (H-A2) is the one most likely to keep the LLM honestly in the method.

---------------------------------------------------------------------------------------------------------------------

## 9. LLM prompt changes and budget

### 9.1 Call 1 — edit the structural hypothesis (replaces the round-2 planner for ANCHOR-S)

- **Input:**
  - the C-raw netlist view;
  - the frozen legacy hint block;
  - I6's zero-LLM hypothesis as text, e.g. "stage 1 (input): M1 M2 · stage 2 (load): M3 M4 · … main path: inp →
    n1 → out · inputs: inp, inn · outputs: out · candidate pairs: (M1,M2) m = 0.8, (M3,M4) m = 0.6, (M5,M7)
    m = 0.1".
- **Instruction:** confirm, correct or re-order the hypothesis; mark inputs and outputs; confirm or veto each
  candidate pair; give at most 2 alternatives with confidences. Explicitly: no coordinates, no labels, no new pairs.
- **Output schema:** `{"circuit_type", "stages":[{"devices","role","order","conf"}], "main_path":[nets],
  "inputs":[nets], "outputs":[nets], "pairs":[{"a","b","verdict":"confirm|veto","conf"}], "global_nets":[nets],
  "alternatives":[{"what","stages|order|sides","conf"}]}`.
- **Removed vs round 2:** `rows`, `cols`, `relations`, `label_nets`, `symmetry_pairs` (free), `axis_devices` (free),
  `rails`.
- **Size and cost.** The round-2 planner used a median 1.2k in / 1.2k out tokens (AG-dev) and 0.9k / 0.8k (ALIGN),
  with latency 17.1 s / 13.3 s. Call 1 is expected at ≈ 1.4k in / 0.6k out, i.e. ≈ $0.013 per call (Sonnet 5 list
  prices $3 / $15 per M tokens).

### 9.2 Call 2 — repair moves (optional; §5.4)

Grid text + crossing report → ≤ 8 moves with one-line reasons, ≈ 1.6k in / 0.3k out ≈ $0.009 per call.

### 9.3 Calls and dollars (cap $75 LLM; development ≤ $25)

| Item | Calls | Cost |
|---|---|---|
| Development: 3 versions × (AG-dev 107 + ALIGN 30 + LTspice 46 + NSX-dev ≈ 20) × 2 calls | ≈ 1,220 | ≈ $14 |
| Post-freeze AG-dev (C\* fixing; seed blocks share one sample) | 214 | ≈ $2.4 |
| AG-test S–L (secondary, once) | 180 | ≈ $2.0 |
| ALIGN 37 + LTspice 54, C-raw | 182 | ≈ $2.0 |
| NSX-v1 C-raw / C-anon / C-desc × 3 sample ids (≤ 56 cells) | ≤ 1,008 | ≈ $11 |
| AG C-anon (90) | 180 | ≈ $2.0 |
| **Total** | **≈ 2,980** | **≈ $33** |

- This replaces the plan's round-2 planner items (§5.2, ≈ $35). I3's optional live-call items stay optional.
- Per circuit at run time: 1–2 calls of 13–17 s recorded latency, converted into zero-LLM budget by §5.2.

---------------------------------------------------------------------------------------------------------------------

## 10. Probe artefacts (`/media/lenovo/data2/netlist2schematic/r3/methodA/`, 920 KB; read-only inputs untouched)

| File | Content |
|---|---|
| `run.sh` | environment: published solver env, API keys unset, `N2S_LEDGER` pointed at a file that stayed absent |
| `A_cachecheck.py` | planner-cache replica check (90/90, 33/34, 17/17, 54/54) |
| `sum_runs.py`, `A_p0.py` → `A_p0.out` | P0a saved-run X + Lw; P0b I3 pools re-read by X + Lw |
| `A_probe.py` → `A_probe_{ag_main_sl,align}.jsonl`; `A_analyze.py` → `A_analyze_*.out`; `A_tiers.py` → `A_tiers.out` | P1 labels, P2 placement arms |
| `A_probe2.py` → `A_probe2_ag_main_sl.jsonl`; `A_analyze23.py` → `A_analyze23.out` | P2b LB / LPsel / LO (AG-dev M) |
| `A_probe3.py` → `A_probe3_ag_main_sl.jsonl` | P5 zero-LLM move search (AG-dev M) |
| `A_p3.py` → `A_p3.out`; `A_probe_lt.py` → `A_probe_lt.jsonl`; `A_analyze_lt.py` → `A_analyze_lt.out` | P3/P4 τ-b against LTspice human drawings |
| `A_critic.py` | P6 round-2 critic acceptance |
| `A_intent_stats.py`, `A_abl.py` | cached-intent statistics; round-2 `nosym` ablation (−1.4 crossings) |

Caveats:
- Round-2 engine, not the r3 engine.
- L1 is emulated by `islands=False`.
- The verification gate is round-2 strict equivalence, not the r3 `verified`.
- The probe's Z prior is cruder than I6's hierarchy.
- ALIGN replies carried the circuit title (I8 leak).
- Wall times were measured at load 60–140 and are not cost evidence.
- Probe 2b and the move search cover the M tier only; the LTspice probe covers 54 small circuits.
