# Method proposal C — component efficacy audit and redesign (ANCHOR round 3)

Designer C, 2026-10-14. Scope: every component of the round-3 method, audited against the user rule (U3: "if an
ablation that removes a component leaves the results unchanged or better, the design is wrong") and the integrity rules
of `ROUND3_DECISIONS.md` §2 (iterate on development data only; credit the LLM only against the strongest zero-LLM
controls at matched budget and label space).

**Evidence base.** Saved round-2 runs and the LLM response cache (both read-only). **No live LLM/VLM call was made**:
every probe patched `n2s.llm._call` to raise, so LLM intents are replays of cached round-2 responses. New probes ran on
the round-2 engine plus the I6 prototype (`r3/I6/final*`). Server workspace
`/media/lenovo/data2/netlist2schematic/r3/methodC/` (scripts `C_p*.py`, outputs `C_p*.out|jsonl`, 0.6 MB; nothing
under `dev/`, `runs/`, `cache/` modified; no download). No commit. Data: AG-dev (`ag_main`, `ag_abl`), AG-test as saved
in round 2, ALIGN, LTspice — all development-exposed. NSX was not touched. Every number is a single-seed pre-freeze
pilot on the round-2 engine; server load was 80–140 on 40 cores, so det-s, not wall time, is the effort measure. All
numbers are re-measured on the r3 engine with three seed blocks before any decision (§6).

Notation: Δ = paired mean (variant − reference), [bootstrap 95% CI, 4,000 circuit resamples], better/worse counts.
X = crossings, Lw = wire-replacing label symbols, XL = X + Lw, B = bends, τ = Kendall τ-b vs the designer drawing
(τ_x, τ_y, τ_mean = mean of axes; chance 0).

---------------------------------------------------------------------------------------------------------------------

## 0. Bottom line

1. **On the headline XL, every round-2 LLM channel loses.** Same cached LLM response, same placement seed:
   - the LLM label list lowers X by 1.89 but raises **XL by +1.72 [+0.44, +2.88]** (AG-dev, n = 90);
   - the LLM's geometric plan (rows/cols/relations/blocks/pairs as soft CP-SAT terms) **adds X +1.89 [+0.69, +3.15]**
     at equal labels (AG-dev), bends +5.67;
   - with labels removed, on AG M/L the soft plan costs **X +13.0 [+7.6, +19.2]** and the LLM roles (rails, ports,
     pairs) **+8.5 [+2.5, +15.5]** (n = 17);
   - the selected ANCHOR drawings have a higher XL than Rules-BoN (4 unlabelled seeds) on every set: AG-dev 8.77 vs
     6.89, AG-test 8.88 vs 6.17, ALIGN 10.61 vs 8.12, LTspice 1.10 vs 0.35.
   Under U3 the round-2 LLM design is wrong; it has to change its job, not its weights.
2. **The geometric effect lives in search and structure:**
   - negotiated rip-up & reroute: removing it costs XL +2.62 [+1.73, +3.60] (ANCHOR), +4.22 (Rules);
   - seed search: best of 4 vs 1 lowers XL −2.07 [−3.21, −1.20] (AG-dev), −1.68 (AG-test), −0.64 (ALIGN); X still
     falls (−1.19, −1.23) when crossings are removed from the selection score, so it is not only selection on the
     outcome;
   - **block-wise placement on I6's functional stages: X −3.13 [−5.20, −1.40], B −12.6 [−16.4, −8.7] vs the flat
     model with the same structures, at 28% of its solver effort (2.54 vs 9.04 det-s)**; L tier X −5.47 (AG M/L, n = 30);
   - **block arrangement is a large free parameter**: over 6 left-to-right orders of the same leaves, X spreads by 4.0
     per circuit; the I6 role order is no better than a random order (−0.27, n.s.); the best of 4 random orders saves
     **−1.87 [−3.00, −0.83]** (AG M/L, n = 30);
   - gate-side heuristic: removing it costs X +2.47 [+1.33, +3.73], B +10;
   - current-flow/rail rows: removing them costs X +3.20 [+0.33, +5.90], B +24, and designer **τ_y 0.497 → 0.098**
     (LTspice, n = 54);
   - implied-bulk rewrite: removing it costs **B +8.0 [+5.7, +10.7] on 30/30** circuits and 10/30 drawings no longer
     verify at any pitch rung.
3. **Inactive or net-harmful today** (U3 violations): the HPWL gate-side local search (identical drawing on 28/30 AG and
   54/54 LTspice circuits); islands (T8 ±0.04; already removed by rule L1); hard symmetry for geometry (removing it:
   X −1.57 [−3.37, −0.07], B −5.0 [−7.7, −2.4]; inactive on LTspice, 53/54 identical); the label decision at weight 0.3;
   the convention term inside the selection score (self-referential).
4. **The LLM has one measured, non-circular strength: functional arrangement that matches designers.** On the 54
   human-drawn LTspice circuits:
   - the LLM's block order predicts the designer's left-to-right order with **τ_x = +0.60 [+0.50, +0.70]**; the I6 role
     order gives +0.01, the netlist line order +0.42 (a leak, I8) and −0.13 once lines are shuffled;
   - it is not the line order in disguise: on the 10 circuits where the LLM order is nearly independent of the line order
     (|τ| < 0.3), it still reaches +0.52 [+0.23, +0.80] while the line order reaches +0.08;
   - realized with the same block-wise placer, LLM blocks + order raise **τ_x by +0.50 [+0.31, +0.67]** (36/6) and
     τ_mean by +0.15 [+0.04, +0.26] over the structural blocks on shuffled netlists, at equal crossings (Δ X −0.02) —
     and at X −0.70 (n.s.) and 42% of the solver effort on AG M/L;
   - the LLM's declared input/output nets alone, used to mirror a drawing left-right (X and B unchanged by
     construction), raise τ_x by **+0.24 [+0.09, +0.40]** on the flat drawing and **+0.31 [+0.15, +0.49]** on the
     structural block-wise drawing (shuffled lines); the name rule (classify_port in/out) never fires.
   Caveat: these LLM answers come from round-2 prompts that saw the original line order and the circuit title (the plans
   echo title words in 48/54 LTspice circuits, I8). C-raw re-calls on development data are the first step of §6.
5. **Redesign = one mechanism: verified arrangement search with semantic proposals** (§3). Placement is block-wise on
   conflict-free I6 stages, with rows aligned across blocks by current-flow level; the search space is
   arrangement × seed; every candidate is routed by negotiated RRR, refined by label/bridge moves priced at one crossing
   per symbol, verified on the emitted file and selected by S = X + Lw + 0.2·B (+ hard terms). The LLM answers three
   questions only — signal direction, functional blocks and their arrangement (primary + 2 alternatives), matched pairs —
   and its arrangements compete in the same verified pool as an equal number of zero-LLM arrangements.
6. **Every component has a pre-declared, non-circular primary outcome and a drop-one acceptance test** (§1.2, §5). A
   component that fails is redesigned once by 10-26 and removed on 10-27. The LLM is credited only against the strongest
   zero-LLM arrangement search at matched candidate budget, on XL or on designer τ with XL non-inferior (§5.3).
7. **Expected** (§7): XL −4 to −6 per circuit vs round-2 ANCHOR on AG M/L (mostly block-wise placement and arrangement
   search); designer τ_mean +0.15 to +0.25 over the strongest zero-LLM control on LTspice/NSX-dev under C-raw; placement
   effort ≤ 0.3× round 2. **Main risk:** the LLM's arrangements may be designer-like but not better *proposals for XL*
   than random/beam arrangements; then the LLM's credit is designer agreement at XL parity, decided on development
   data (§9).

---------------------------------------------------------------------------------------------------------------------

## 1. Outcomes and the acceptance rule (pre-declared, non-circular)

### 1.1 Primary outcomes (for `METHOD_V3.md` §metrics)

| Code | Outcome | Definition | Gold / source | Circular? |
|---|---|---|---|---|
| X | crossings | proper crossings between wires of different nets on the read-back drawing, junction dots excluded (`crossings_diffnet`, WP-K) | geometry | no |
| XL | **X + Lw** (headline) | X plus wire-replacing label symbols (labels of nets drawn with ≥ 2 label symbols; a bridge pair counts 2) | geometry | no |
| B | bends | geometric bends (`metrics._geometric_bends`) | geometry | no |
| τ | designer agreement | Kendall τ-b of device x and y order vs the designer drawing, mean of axes; τ_x, τ_y reported (I8 `designer_metrics.order_agreement`, own-slot, chance 0) | LTspice core (dev), NSX-dev-B (dev), NSX-v1 (confirm) | no (designer artefacts never reach the method) |
| MP | mirrored-pair F1 | pairs drawn mirror-symmetric (same row, axis-symmetric centres ± 1 slot, opposite gate sides) vs gold pairs | ALIGN `.const.json` symmetry pairs (dev, after the WP-I mirror under D-2), NSX-dev designer pin-geometry mirror pairs (dev), NSX-v1 (confirm) | no |
| V | verified rate | contract §2.4 `verified`, ITT (undecided = not verified) | contract | no |
| T | runtime | placement det-s per circuit; isolated wall per tier (quiet window); LLM latency | — | no |

- The selection score is an optimizer, not an outcome: **S = X + Lw + 0.2·B + 5·hard + 0.001·WL** (+ 1e-6·area). It
  contains XL because the method optimizes the headline. Every search component therefore also reports an outcome
  that is not in S (τ, MP, V) and the held-out-term check (re-select without the X term, report X).
- `convention_score` leaves S and every outcome table (it scored our drawings against our own recognizer); it may
  appear only in an appendix next to the human value (plan §2.5 #16).

### 1.2 Acceptance rule (U3, operationalized for component k)

- **A1 effect.** Drop-k worsens k's primary outcome O_k by at least m_k with the one-sided 95% bootstrap bound beyond 0
  (circuit resampling, means, three placement seed blocks pooled), **and** k is active: drop-k gives an identical drawing
  on < 80% of in-scope circuits. m_k: X/XL 0.27 per circuit (δ_X from ANCHOR's seed blocks, I3 §7.3); B 1.0; τ 0.03;
  MP 0.05; V 2 pp; T 20%.
- **A2 no harm.** On each other primary outcome, drop-k is not better than k by more than the margin (X/XL 0.27, B 1.0,
  τ 0.03, V 1 pp; symmetry has a declared XL margin 0.5, §5.1 row 10), one-sided 95%.
- **A3 credit (LLM only).** §5.3.
- **Decision.** Pass → keep. Fail → one pre-declared redesign (§5.1 last column) by 10-26, re-tested on the same
  development sets; still failing on 10-27 → removed or reverted to the simpler level. "Unchanged" (an A1 interval that
  contains 0, or an inactive component) is a failure.
- **Scope.** Each row is tested on the circuits that contain what the component acts on (symmetry: circuits with
  accepted pairs; arrangement: ≥ 3 blocks); out-of-scope circuits must give identical drawings (checked).

---------------------------------------------------------------------------------------------------------------------

## 2. Audit of every component

| # | Component | Evidence before this stage | New evidence (probe) | Verdict |
|---|---|---|---|---|
| 1 | Negotiated RRR | T8 norrr ANCHOR X +2.40 (0/26), Rules +4.22; I5 GMR 1.29–1.36, 0 worse | P1c: XL **+2.62 [+1.73, +3.60]** (ANCHOR), +4.22 [+2.64, +6.07] (Rules) when removed | **keep** (X) |
| 2 | Seed search (best of K) | I5: K 1→4 GMR 1.137; 1.065 n.s. with crossings held out | P1b (Rules-BoN pools): K4−K1 XL **−2.07 [−3.21, −1.20]** AG-dev, −1.68 [−2.39, −1.03] AG-test, −0.64 [−1.18, −0.18] ALIGN, −0.17 [−0.33, −0.04] LTspice; X with the X term held out −1.19 [−2.34, −0.31], −1.23 [−1.96, −0.57] (AG); B −5.3 / −5.1 | **keep**, generalized to arrangement × seed |
| 3 | Functional hierarchy → block-wise placement | I6 probe (10 L, 1 seed): H −20% X at 42% det-s | P2 (AG M/L, n = 30): H6 − F6 X **−3.13 [−5.20, −1.40]** (20/5), B **−12.6 [−16.4, −8.7]**, L tier −5.47 [−8.60, −2.53], M −0.80 n.s.; det-s 2.54 vs 9.04. LTspice: X +0.02, B +2.0 [+1.0, +3.2], τ_y −0.10 [−0.18, −0.04] (local rows only) | **promote to the default placer**, with rows aligned across blocks (§3.2) |
| 4 | Block arrangement — *new* | none (I6 composes in a fixed role order) | P6 (AG M/L, n = 30; same leaves, 6 orders): X spread 4.03/circuit; mean(random) − role −0.27 n.s.; **best of 4 random − role −1.87 [−3.00, −0.83]**; best of 6 −2.20 [−3.27, −1.23]; B best of 6 −3.27. LTspice: X −0.11, B −0.83 | **new search dimension** |
| 5 | Round-2 LLM intent (soft plan, LLM rails/pairs in the flat model, LLM label list) | round 2: other intent parts did not help on top of labels; I3: label set = a prompt rule | P1a (seed 0, same response): labels-only − default XL **+1.72 [+0.44, +2.88]**; full plan − labels-only X **+1.89 [+0.69, +3.15]**, XL +2.28, B +5.67 (AG-dev); roles − labels X +1.32 [+0.36, +2.32] (AG-test). P2 (labels removed, AG M/L n = 17): llm_plan X **+13.0 [+7.6, +19.2]**, llm_roles **+8.5 [+2.5, +15.5]**. LTspice: llm_plan τ_mean 0.496 (best of all variants), X +0.2 | **removed** as a placement input and as the label decision |
| 5′ | LLM functional arrangement for the block-wise placer | I6 llm_blocks: LLM blocks ARI 0.25 vs stages | P2 AG M/L: H6llm − H6 X −0.70 [−2.83, +1.43], B +4.8 [+0.2, +9.2], det-s 1.08 vs 2.54. P2 LTspice (shuffled): **τ_x +0.50 [+0.31, +0.67]** (36/6), τ_y −0.21, τ_mean **+0.15 [+0.04, +0.26]**, X −0.02. P7: LLM order vs designer τ_x **+0.60**; on circuits with LLM ⟂ line order +0.52 vs line +0.08 | **the LLM's new job** (§3.3) |
| 5″ | LLM signal direction | — | P2/P6: mirror by LLM-declared ports: flat (shuffled) τ_x **+0.24 [+0.09, +0.40]** (11/2), structural block-wise **+0.31 [+0.15, +0.49]** (16/4), τ_mean 0.274 → 0.428; X, B unchanged by construction; name rule 0 flips | **part of the LLM's job** |
| 6 | Label decision | I3: LLM ∩ conv_s = topo_s on 80/90; its −0.37 X vs topo_s bought with +1.9 symbols outside conv_s; λ\* CI 0.14–0.60 | P1b: ANCHOR (score weight 0.3) XL above Rules-BoN by +1.88, +2.71, +2.48, +0.75 (AG-dev, AG-test, ALIGN, LTspice); re-selecting the same pool at λ = 1 gains −0.53 [−0.87, −0.26], −1.38 [−2.16, −0.79], −1.27 [−2.61, −0.39], −0.67 [−1.40, −0.15] but stays +1.33 above Rules-BoN (3 of 4 pool members carry labels). P4: 14–24% of crossings lie on a wire run with ≥ 3 crossings; greedy label + bridge headroom at λ = 1: 0.32–0.61 XL per circuit (L tier 0.83–1.43, S tier 0) | **redesign**: post-route label/bridge refinement on every candidate at λ = 1, structural eligibility, no LLM; **removed** if A1 fails |
| 7 | Current-flow + rail rows | I5: reduced/conv 1.55 ALIGN, 0.91 n.s. AG | P2 AG M/L: norows X **+3.20 [+0.33, +5.90]**, B **+24.5**; LTspice: **τ_y 0.497 → 0.098** (orig), 0.436 → 0.057 (shuffled); τ_mean −0.23 [−0.33, −0.14] / −0.16 [−0.24, −0.09] | **keep**; also across blocks |
| 8 | Gate-side heuristic | I5: none/anchor GMR 1.16 (AG conv placement); hurts on Weave's order (ALIGN) | P2 AG M/L: none − heuristic X **+2.47 [+1.33, +3.73]** (23/3), B +10.0; L tier +4.07 | **keep** |
| 9 | Gate-side local search (HPWL) | T8 noflip ±0.04; I5 heur/anchor GMR 1.01 | P2: identical on 28/30 AG and 54/54 LTspice; a crossing-proxy local search (L-shaped MST segments, new) is worse than the heuristic: X +1.29 [+0.35, +2.41] (n = 17) | **remove**; proxy variant rejected |
| 10 | Symmetry (hard) | T8 nosym: ANCHOR X 0.00, B −2.04 [−3.58, −0.69]; Rules X −1.40 [−2.96, −0.20]; r2 silently drops it in 15% of AG-dev | P2 AG M/L: nosym X **−1.57 [−3.37, −0.07]**, B **−5.0 [−7.7, −2.4]**, identical 7/30; LTspice 53/54 identical | **redesign**: block-local, conflict-free, hard only for high-margin kinds, LLM pair semantics; primary outcome MP (designer gold) with an XL margin 0.5 |
| 11 | Conflict-resolved recognition (I6) | r2 structures INFEASIBLE on 27/27 conflict circuits; one-partner FEASIBLE/OPTIMAL 47/47; witness | P2: F6 (I6 structures, flat) − round-2 flat: X −0.50 n.s. (AG), −0.35 [−0.70, −0.07] (LTspice), B −2.9 (LTspice) | **keep**; outcome MP on the conflict subset + 0 silent relaxations |
| 12 | Islands | T8 noislands X ±0.04 | P1c: XL −0.31 (ANCHOR), −0.18 (Rules) when removed, n.s. | **removed** (rule L1) |
| 13 | Implied bulk / rail glyphs | I2: 69/807 r2 drawings with an unresolved implied bulk | P5 (AG S/M, n = 30, same placement): all-4-terminal − implied **B +8.0 [+5.7, +10.7]** (30/0), wires +5.6, rail glyphs +5.6; **verified 20/30 vs 30/30**; X +0.03 n.s. | **keep** (with I2's resolution rule) |
| 14 | Verification gate + pitch ladder | I5: base pitch passes 39/45 AG, 17/20 ALIGN under the certificate | P5: 12/30 all-4-terminal drawings needed rung > 0 | **keep** (V) |
| 15 | Convention term in S (10·(1 − conv)) | I5 root cause f; 79–81/90 selections are the min-crossing candidate anyway | — | **remove** unless dropping it lowers τ by ≥ 0.03 on dev |
| 16 | Caption / description | T8 nocap XL +0.58 [+0.16, +1.09] (separate processes); I3 +0.58 [−0.07, +1.22] on common placements | — | not a component under C-raw; C-desc stays a secondary condition |

### 2.1 Designer agreement on LTspice (P2, n = 53–54; seed 0; the two "+ LLM direction" rows are paired over the 51 circuits where both τ values are defined)

| Drawing | lines | τ_x | τ_y | τ_mean | X |
|---|---|---|---|---|---|
| round-2 flat rules | original | 0.306 | 0.497 | 0.400 | 0.59 |
| round-2 flat rules | **shuffled** | 0.107 | 0.436 | 0.261 | 0.61 |
| flat, I6 structures (F6) | shuffled | 0.128 | 0.531 | 0.318 | 0.17 |
| block-wise, I6 stages, role order (H6) | shuffled | 0.089 | 0.439 | 0.266 | 0.30 |
| block-wise, **LLM blocks + LLM order** (H6llm) | shuffled | **0.586** | 0.232 | **0.416** | 0.28 |
| flat with the LLM soft plan (llm_plan) | shuffled | 0.622 | 0.338 | 0.486 | 0.96 (AG M/L: +13 X) |
| F6 + **LLM direction** (mirror) | shuffled | 0.388 | 0.531 | **0.468** | 0.17 |
| H6 + LLM direction | shuffled | 0.397 | 0.439 | 0.428 | 0.30 |
| no rows (norows) | shuffled | 0.160 | **0.057** | 0.102 | 0.57 |

Reading:
- Shuffling the netlist lines (as C-raw does) removes most of the engine's τ_x: the engine's left-right order came
  from the designer's line order (I8), not from semantics.
- The LLM restores it, through its block order (τ_x 0.586) or through its direction alone (0.388–0.397). No zero-LLM rule
  in the engine does this (role order τ_x 0.089; name direction rule 0 flips).
- The LLM block-wise drawing loses τ_y (0.232 vs 0.531 flat): the probe composed blocks with their local rows. Rows
  aligned across blocks by current-flow level are part of the design (§3.2) and must recover τ_y (row 7 of §5.1 tests
  it). Rows are the strongest τ_y component (0.436 → 0.057 without them).
- The flat soft plan has the highest τ_mean but is unusable on crossings (AG M/L +13 X); this is why the LLM's
  arrangement must be consumed by a placer that cannot be pulled apart by it (block-wise composition), not by soft
  terms.

---------------------------------------------------------------------------------------------------------------------

## 3. Redesigned method: verified arrangement search with semantic proposals

### 3.1 One mechanism

The drawing is the best verified candidate of a search over **arrangements × seeds**. An arrangement is a discrete
object: a partition of the devices into functional blocks (unions of I6 stages), a left-to-right block order, a band per
block (main / top / bottom), a horizontal mirror per block, a global direction, and the matched pairs. Each candidate
is placed block-wise (convention CP-SAT per block, rows aligned across blocks), oriented, routed by negotiated RRR,
refined by label and bridge moves priced at one crossing per symbol, verified on the emitted file and scored by S. The
LLM contributes semantic proposals inside this space; it never writes coordinates or soft constraints.

```
anchor_v3(c, cfg):                                   # c = IR under C-raw (no title, shuffled lines, renumbered names)
  roles = RoleMap(c, mode="declared")                # WP-H: R0-R3 rails, explicit roles
  st    = Structures(c, roles)                       # WP-H: joint selection, one partner, banks, margins
  H     = build_hierarchy(c, st, roles)              # WP-H: stages, merge/split (K_max 16), SignalFlow
  A_s   = H.default_arrangement()                    # role order, bands by role, direction from SignalFlow
  sem   = None
  if cfg.llm:                                        # one call, §3.3
      sem = validate_plan(llm_plan(view(c), H.view(), st.view(), roles.view()), H, st)
  A     = proposals(A_s, sem, n=4)                   # ANCHOR: [sem.primary, sem.alt1, sem.alt2, A_s]
                                                     # zero-LLM controls: [A_s] + 3 x (random | beam | structural)
  for a in A: a.direction = sem.direction if sem else H.signalflow_direction()
  st_a  = st.with_pairs(sem.matched, veto=sem.not_matched) if sem else st   # one partner; LLM pairs soft
  cands = []
  for a in A:
      leaves = LEAF_CACHE.get_or_solve(c, st_a, a.partition, seeds=(0, 1))   # per-block CP-SAT, witness hint
      for s in (0, 1):
          pl = compose(leaves[s], a, align_rows="flow_level")   # order, bands, block mirror, global rows aligned
          pl = orient_heuristic(pl, st_a)                       # gate toward its drivers; pairs mirrored jointly
          d  = realize_route(c, pl, rrr=4)                      # implied bulk, rail glyphs, ports, negotiated routing
          d  = mirror_if(d, a.direction)                        # geometric mirror of the routed drawing, text unmirrored
          d  = label_refine(d, E=eligible(c, roles, H), lam=1.0, budget=E_cap)  # whole-net + bridge edits
          v  = verify_or_ladder(d)                              # contract §2.4; pitch ladder; rung recorded
          cands.append(Cand(S(d) if v.verified else INF, d, a, s, v))
  best = min(cands, key=S)
  near = [x for x in cands if x.S <= best.S + 0.5]             # eps fixed now, never tuned
  return max(near, key=lambda x: rank_in(sem, x.a)) if sem else best   # tie-break: LLM primary, then alternatives
```

Budget (fixed now, equal for ANCHOR and every zero-LLM control): **K = 8 routed candidates** (4 arrangements × 2
seeds); label refinement ≤ E_cap moves per candidate (I3's caps 77/15/8 for S/M/L); leaves are cached per
(partition, block, seed) and reused by every order, band and mirror of that partition, so arrangement search costs
routing, not CP-SAT. The mirror is applied to the routed drawing (a geometric reflection), so X, B and verification are
exactly unchanged by it.

### 3.2 Components (what each does, what changed, which outcome it serves)

| Component | Algorithm (r3) | Change vs round 2 | Primary outcome |
|---|---|---|---|
| RoleMap + conflict-free Structures (I6) | joint CP-SAT set packing, one partner, banks, margins; R0–R3 | as I6 | MP (conflict subset), V |
| Block-wise placement | per-block convention CP-SAT (flow order, stacks, hard pairs inside the block), det max(0.3, 0.05·n_b), witness hint, CONSTRUCTIVE return; **composition aligns rows globally**: each leaf row is mapped to the global current-flow level of its devices (supply-connected on the top row, ground-connected on the bottom row), so rail rows hold across blocks | becomes the default placer for every circuit with ≥ 2 blocks (flat for one block) | XL, T; τ_y via row alignment |
| Arrangement search | arrangements × seeds; generators: structural default, LLM primary/alternatives, random, beam (block swaps, band moves, block mirrors, scored by the routed evaluator) | new | XL |
| Global direction | geometric left-right mirror of the routed drawing so that `signal_in` lies left of `signal_out`; source = LLM (ANCHOR) or SignalFlow (controls) | new | τ_x |
| Orientation | `_choose_orientations` only | `_optimize_flips` deleted | X, B |
| Symmetry | hard inside a block for accepted differential/cross-coupled pairs with margin ≥ 0.5; soft (W_SYM) for mirror loads and LLM-added pairs; LLM vetoes drop a pair; axis per (group, block); I6 lemma | block-local; hard set narrowed; LLM pair semantics | MP (+ XL margin 0.5) |
| Routing | negotiated RRR (4 iterations), junction rules, rail stubs | as round 2 | X |
| Label refinement | on each routed candidate: (a) whole-net label for n ∈ E_net if c_n(remaining) − p_n > 0; (b) **bridge**: replace one wire run carrying k ≥ 3 crossings by a label pair at its two ends (2 symbols) if the label boxes are free; each move accepted iff ΔS < 0 after re-verification; greedy by gain | replaces "LLM label list + pool at weight 0.3"; λ = 1; drawing edit, no re-placement (I4 `stimuli` editor logic) | XL (M/L tiers) |
| Selection | S = X + Lw + 0.2·B + 5·hard + 0.001·WL; ties within 0.5 go to the LLM's arrangement rank | label weight 0.3 → 1 per wire-replacing symbol; convention term removed | XL; τ via tie-break |
| Implied bulk / rail glyphs | `three_terminal_ok` iff the bulk is a named drawn rail (I2 railspec) | I2 fix | B, V |
| Verification gate | contract `verified` on the emitted file; pitch ladder | I1/I2 | V |
| Containers | one container per block of the selected arrangement; boundary ports; quotient check | partition may come from the LLM | Q (structure claim) |

Label eligibility (structural): `E_net` = I3 `conv_s` (bias references, gate-only external lines, clock phases);
`E_bridge` = `E_net` ∪ {non-rail nets with fan-out ≥ 3 that carry no forward SignalFlow edge}. V_s (labels on
signal-path nets) is a reported guardrail; it is 0 for `E_net` by construction.

### 3.3 The LLM: job, prompt, intent schema, validation, budget

**Job.** The LLM answers the questions that the engine cannot answer from structure and that a designer answers from
function: (1) where the signal enters and leaves; (2) which functional blocks exist and how a designer arranges them
(order, bands, block mirrors), plus up to two alternative arrangements; (3) which devices a designer would draw as
mirrored pairs. It no longer proposes rows/cols, relations, rails, label nets or symmetry for the flat CP-SAT
(P1a/P2: harmful) and no longer sees the circuit title.

**Prompt v3 (one call per circuit, T = 0, sample id 0; NSX: sample ids {0, 1, 2} pre-registered).**

```
SYSTEM: You are a senior analog IC designer. You decide how a transistor-level schematic is ARRANGED.
        You never give coordinates. Answer only with the JSON object.
USER:   Netlist (names as written, no title, device order random), {n} devices:
        <SPICE lines: instance, nodes, model, size class>
        Declared ports: inputs [...], outputs [...], inout [...] (may be empty)
        Rails (computed): supply [...], ground [...], body [...]
        Stages (computed; every device in exactly one stage):
          S1 [M1 M2 M3]   diffpair(M1,M2; tail M3) margin 0.91
          S2 [M4 M5]      mirror(M4 diode, M5) margin 0.80
          ...
        Stage signal flow (computed): S1->S2 via n3; S2->S4 via vout1; feedback S4->S1 via vfb
        Matched-pair candidates (computed): (M1,M2) diff 0.91; (M4,M5) mirror 0.80; bank {M7,M8,M9}
        Decide:
        1 direction: the nets where the signal ENTERS and where it LEAVES.
        2 blocks: group whole stages into functional blocks (every stage in exactly one block); one function word per
          block from {bias, reference, input, gain, load, output, cmfb, startup, switch, clock, other}.
        3 primary arrangement: left-to-right order of the blocks in the main band; optional top/bottom band per block;
          optional horizontal mirror per block.
        4 alternatives: up to 2 other arrangements a designer would also draw (different order or bands).
        5 matched: pairs to draw mirror-symmetric (from the candidates or two identical devices; one partner per
          device) and candidate pairs NOT to mirror.
        JSON: {"function": str, "signal_in": [...], "signal_out": [...],
               "blocks": [{"id": "B1", "stages": ["S1"], "function": "input"}],
               "primary": {"order": ["B3","B1","B2"], "top": [], "bottom": ["B4"], "mirror": []},
               "alternatives": [{...}, {...}], "matched": [["M1","M2"]], "not_matched": [["M7","M8"]]}
```

**Validation (`validate_plan`, WP-J).** Unknown names dropped; blocks must cover the stages exactly once (uncovered
stages become singleton blocks after the last block, recorded); orders must be permutations; matched pairs must have
the same kind and one partner (conflicts resolved by I6 margins; LLM pairs soft); `signal_in`/`signal_out` must be
non-rail nets; an empty or invalid answer falls back to `A_s` with `llm_status`. The answer is cached by prompt hash
(offline mode raises `CacheMiss`, plan §2.4 R-4 style guard).

**Why stage unions, not device lists.** The P2 LLM partition was device-level (round-2 prompt). It matched the
structural crossings at 42% of the solver effort but cost bends (+4.8) and τ_y. Stage unions keep channel-connected
stacks and accepted pairs intact, keep the leaf cache valid across arrangements, and leave the LLM the decision where
designers actually differ: grouping and order.

**Budget.** Input ≈ 3k tokens (netlist 1.5k at 45 devices, structure 0.8k, instructions 0.6k), output ≈ 0.6k: ≈ $0.02
per Sonnet-5 call. Development: ≈ 240 circuits per prompt version (AG-dev S–L + XL, ALIGN 37, LTspice 54; NSX-dev-B
when available) × ≤ 4 versions + 2 extra samples on LTspice/NSX-dev for the final version ≈ 1,150 calls ≈ **$23**.
Confirmation (NSX-v1 C-raw/C-anon/C-desc × 3, AG-test 90, ALIGN/LTspice C-raw) ≈ 600 calls ≈ **$12**, replacing the
planner calls already in plan §5.2. Net addition ≈ $23; total LLM spend stays under the $75 cap. Latency: one call
(recorded Sonnet latency 8.8/17.3/21.0 s for S/M/L) overlaps with the leaf solves of `A_s`.

---------------------------------------------------------------------------------------------------------------------

## 4. Integration with the plan (IR §2.2, contract §2.4, work packages §3)

**IR (§2.2).** No change to `Circuit`. New derived objects, keyed by circuit hash and `RoleMap.key`:

```python
@dataclass(frozen=True)
class Arrangement:            # n2s/hierarchy.py (WP-H)
    partition: tuple          # blocks, each a sorted tuple of stage ids
    functions: tuple          # one function word per block
    order: tuple              # block indices, left to right (main band)
    top: tuple; bottom: tuple # block indices in the top / bottom band
    mirror: frozenset         # blocks mirrored horizontally
    direction: int            # +1: signal_in left of signal_out; -1: drawing mirrored
    pairs: tuple; vetoed: tuple
    source: str               # struct | llm0 | llm_alt1 | llm_alt2 | rand<k> | beam<k>
    def key(self) -> str: ... # canonical hash (WL tie-breaks)

@dataclass
class SemanticPlan:           # n2s/agent.py (WP-J)
    function: str; signal_in: list; signal_out: list; blocks: list
    primary: dict; alternatives: list; matched: list; not_matched: list
    status: str               # ok | partial | invalid | cache_miss
```

Candidate rows gain `arr_source, arr_key, seed, S, label_moves, bridge_moves, eps_tiebreak, llm_status`; result rows
gain `tau_x, tau_y, tau, mp_f1` (where gold exists) and `arrangement` (JSON).

**Contract (§2.4).** No new part. A bridge is two visible net labels carrying the net's name at the ends of a removed
wire run; binding (B) unions label cells by visible name exactly as for round-2 fallback labels, and
`label_wire_syms` counts them. The direction mirror is a reflection of the drawing (text unmirrored), re-verified like
any other candidate. Containers follow the selected arrangement and are checked by Q; the LLM's function word is
container text (typed `container`, never a name anchor).

**Work packages (§3.2) — changes.**

| WP | Change | Files (owner unchanged) |
|---|---|---|
| WP-H | `Hierarchy.default_arrangement()`, `Arrangement`, `arrangements_random(k, seed)`, `arrangement_neighbours(a)`, SignalFlow direction, partition validation | `hierarchy.py` |
| WP-P | `place_blockwise(c, st, arrangement, seed, cfg)` with `LeafCache`; `compose(leaves, arrangement, align_rows="flow_level")`; bands; block mirror; `gate_side='heuristic'` default (local search deleted); block-local symmetry with the hard/soft split | `place.py` |
| WP-G | drawing-level edits: `bridge(sch, run)`, `label_net(sch, net)`, `mirror(sch)` with box checks and re-verification; containers for the selected arrangement | `realize.py` |
| WP-J | prompt v3 (`PLAN_V3`), `validate_plan`, `SemanticPlan`; `search.py`: arrangement × seed pool, generators (struct/llm/random/beam), budgets, S, ε tie-break, candidate logs; `labels.py`: `eligible()`, `refine()`; score config `xl` | `agent.py`, `search.py`, `labels.py`, `configs/reader_cost.json` |
| WP-F | config fields and `N2S_ABL` flags for every row of §5.1 (`noarr`, `nodir`, `noblockwise`, `noalignrows`, `norefine`, `nobridge`, `nosym`, `noorient`, `noorder`, `norailrow`, `noimplied`, `noladder`, `convscore`, `llm=off`); `run_factorial.py` component matrix | `config.py`, `ablation.py`, `scripts/run_factorial.py` |
| WP-K | `crossings_diffnet`, `label_wire_syms` with bridges, `analyze_components.py` (A1–A3, identical-drawing counts, seed-block pooling, scope rule) | `metrics.py`, `scripts/analyze_components.py` |
| WP-I | development designer gold: LTspice core τ (C-raw), NSX-dev-B τ and mirror pairs, ALIGN `.const.json` pairs → `designer_metrics.mp_f1()` | `designer_metrics.py`, `datasets.py` |
| WP-M | method section = §3.1; results = the §5 matrix; the LLM's claim is the hypothesis of §5.3 that holds | `paper/**` |

Changes to decisions recorded in the plan (need the lead's sign-off):
- I4 decision (a) "published score 0.3 × n_labels" → `score='xl'`: the decisions file makes X + Lw the headline, and
  P1b shows that the 0.3 score selects drawings that lose on it.
- The I3 label decision (outcomes N/S/T/T′/I) stays as an analysis of the round-2 label channel; it is no longer the
  LLM's method contribution.
- I6 D5 "H as container placement" → H (with aligned rows) is the default placer, confirmed on AG-dev by 10-24.

---------------------------------------------------------------------------------------------------------------------

## 5. Ablation and control matrix with acceptance criteria

### 5.1 Drop-one matrix (development data; three placement seed blocks; common evaluator)

Sets: AG-dev S–L (90; geometry rows on M/L), AG-dev XL (17, descriptive), ALIGN core 21 (C-raw), LTspice core 46
(C-raw; designer τ), NSX-dev-B (C-raw; τ, MP) when G3 passes, ALIGN `.const.json` pairs (MP). Component rows run at the
single-candidate level (arrangement `A_s` or the LLM primary, seed blocks {0, 1000, 2000}); search rows (2, 4, 15b) run
at K = 8.

| # | Component | Drop-k | Primary O_k (scope) | m_k (A1) | Guardrails (A2) | Pre-declared redesign if A1 fails |
|---|---|---|---|---|---|---|
| 1 | RRR | `rrr_iters=0` | X (all) | 0.27 | V | — |
| 2 | Seed search | 2 → 1 seed per arrangement (K 8 → 4) | XL (M/L); X with the X term held out | 0.27 | τ, V, T | — |
| 3 | Block-wise placement | flat CP-SAT, I6 structures, 10 det-s | XL (≥ 2 blocks) and T | 0.27 and det-s ≤ 0.6× | τ, MP, V, area ≤ +40% | flat + contiguity (I6 FC) |
| 3a | Row alignment across blocks | local leaf rows | τ_y (LT, NSX-dev) | 0.03 | XL, B | rail rows only (no flow levels) |
| 4 | Arrangement search | `A_s` only, K via 8 seeds | XL (≥ 3 blocks) | 0.27 | τ, V | beam neighbourhood instead of random |
| 5 | Global direction | no mirror | τ_x (LT, NSX-dev) | 0.03 | XL, B unchanged by construction | — |
| 6 | Label refinement | `norefine` | XL (M/L) | 0.27 (L) / 0.2 (M/L pooled) | V_s, B | whole-net only or bridge only; else **remove labels** (wires, rail glyphs, port terminals) |
| 7 | Current-flow + rail rows | `noorder`, `norailrow` separately | B (all), τ_y | B 1.0; τ_y 0.03 | XL | — |
| 8 | Gate-side heuristic | `gate_side=none` | X, B (MOS/BJT whose control net has other pins) | 0.27 | τ | — |
| 9 | Gate-side local search | already removed | — | — | — | — |
| 10 | Symmetry | `symmetry=off` | MP (circuits with gold pairs) | 0.05 | **XL margin 0.5**, B margin 2.0 | soft for all pairs (W_SYM set once on AG-dev); else hard only for diff/cross-coupled |
| 11 | Conflict-free recognition | round-2 recognizer with r2 fallback | MP and silent relaxations (27 conflict circuits) | 0.05 / ≥ 1 relaxation removed | X | — |
| 12 | Implied bulk | 4-terminal MOS everywhere | B (circuits with MOS), V | B 1.0; V 2 pp | X | — |
| 13 | Gate + ladder | rung 0 only, r2 gate | V | 2 pp | — | — |
| 14 | Convention term in S | `convscore=on` | τ | keep the term only if it raises τ ≥ 0.03 | XL | — |
| 15 | LLM (whole) | §5.3 | XL and τ | A3 | V, T | §9 fallback ladder |
| 15a | LLM direction | SignalFlow direction | τ_x | 0.03 | XL | — |
| 15b | LLM arrangements | equal number of zero-LLM arrangements (best of random/beam) | XL; τ | 0.27; 0.03 | V | LLM ranks 12 zero-LLM arrangements, top 3 routed |
| 15c | LLM pair semantics | I6 pairs only | MP | 0.05 | XL 0.5 | — |
| 15d | LLM tie-break | none | τ | 0.03 | XL ≤ 0.5 by construction | — |

Every row prints identical-drawing counts and the noise band (identical-rerun rate and p95 |ΔX| of a re-run of the full
configuration). The same matrix is re-run once on NSX-v1/AG-test after the freeze and reported as it comes out.

**Compute.** Component rows: 14 rows × 157 circuits × 3 seed blocks ≈ 6.6k realizations; search rows: 3 × 157 × 3 × 8
≈ 11.3k. ≈ 18k realizations ≈ 50 CPU-hours (S/M seconds, L ≈ 30 s unloaded) ≈ 3–4 h on 16 workers, inside the D1/D3
windows of §6.

### 5.2 Whole-system controls (headline tables; matched K = 8 and matched label space)

| Control | Definition | Why it is strong |
|---|---|---|
| C_flat8 | round-2 flat placement with I6 structures, 8 seeds, same router and refinement | Rules-BoN generalized; seed search is the best round-2 configuration on XL (P1b) |
| C_struct8 | block-wise, `A_s`, 8 seeds | removes only the arrangement search |
| C_rand | block-wise, `A_s` + 3 random arrangements, 2 seeds each | P6: best of 4 random orders already saves −1.87 |
| C_beam | block-wise, beam (width 2) over block swaps/band moves/mirrors, 8 routed evaluations | adaptive zero-LLM search at the same evaluation count |
| C_dir | the best of the above + SignalFlow direction | strongest zero-LLM direction rule |
| ELK (K = 1, 4), Weave (polarity-safe input) | external generators | plan §4.3 |

The **strongest zero-LLM control** is the member of {C_flat8, C_struct8, C_rand, C_beam, C_dir} with the lowest mean S
on post-freeze AG-dev S–L (fixed on 10-30 with C\*, by I3's rule).

### 5.3 LLM credit (A3), pre-declared

- **H-LLM-XL.** ANCHOR (K = 8: LLM primary + 2 alternatives + `A_s`, 2 seeds each) vs the strongest zero-LLM control;
  outcome XL; one-sided superiority at α = 0.05 (Holm over the control family); estimate with CI.
- **H-LLM-τ.** ANCHOR vs C_dir on τ_mean; XL non-inferior at 0.27 (one-sided 95%).
- **Activity check (C-anon).** ANCHOR's selected arrangement differs from C_dir's in ≥ 25% of cells, else "the LLM
  channel is inactive without names" (I8 H3 rule).
- The LLM passes A3 on development data if H-LLM-XL or H-LLM-τ holds on AG-dev S–L ∪ ALIGN core (XL) and LTspice core
  ∪ NSX-dev-B (τ). Confirmatory: NSX-v1 (C-raw) and AG-test. The paper's LLM claim is exactly the hypothesis that held.

---------------------------------------------------------------------------------------------------------------------

## 6. Development iteration protocol (10-15 → 10-28)

| Date | Step | Data | Output / gate |
|---|---|---|---|
| 10-15/16 | flags and stubs (WP-F); `place_blockwise` + `LeafCache` + row-aligned `compose` (WP-P, from `C_p6_arrange.py` and I6 `hierprobe`); arrangement pool (WP-J); `score='xl'` | — | unit tests: leaf reuse exact; mirror leaves X/B/verdict unchanged; aligned rows put rail-connected devices on the extreme rows |
| 10-17 → 10-19 | **D1 zero-LLM audit** on the r3 engine: rows 1–14 of §5.1 | AG-dev S–L, ALIGN core (C-raw), LTspice core (C-raw) | `analyze_components.py`; **G-A (10-20)**: A1/A2 per component |
| 10-19 → 10-20 | prompt v3.0, one sample, C-raw | AG-dev S–L + XL, ALIGN 37, LTspice 54 (≈ 240 calls, ≈ $5) | first read of H-LLM-XL / H-LLM-τ; checks whether the P7 τ_x survives without title and line order |
| 10-21 → 10-23 | prompt revisions v3.1–v3.3, each a full development pass; every change logged with its reason and the development numbers behind it | same + NSX-dev-B if G3 is early | final prompt by the fixed rule: lowest mean S on AG-dev S–L, ties by τ_mean on LTspice |
| 10-24 | **integrated r3 dry run** (decisions §3.6), full §5.1 matrix, three seed blocks, prompt final | AG-dev, ALIGN core, LTspice core, NSX-dev-B; ALIGN `.const.json` (MP) | "integrated green"; I6 D5 confirmed |
| 10-25 → 10-26 | **G-B gate**: accept / redesign / remove (§1.2); LLM A3 on development data | same | written decision table; one redesign per failing component |
| 10-27 | re-test redesigned components; remove those still failing; render freeze | same | final component list |
| 10-28 | **method freeze** | — | `v3-method-freeze`; the matrix rerun is confirmatory only |

Integrity: AG-test, NSX-v1 and every NSX C-anon cell stay unrun before the freeze; at most four prompt versions; K, the
seeds, λ = 1 and ε = 0.5 are fixed now and never tuned; W_SYM is the only weight that may be set (once, on AG-dev) and
only if row 10 fails A2.

---------------------------------------------------------------------------------------------------------------------

## 7. Expected effect sizes (with the probe evidence they rest on)

| Contrast (development) | Expected | Evidence |
|---|---|---|
| Block-wise vs flat, AG M/L | XL −3 to −5 (L −5); B −12; det-s ≈ 0.3× | P2 (n = 30): −3.13 [−5.20, −1.40]; L −5.47; B −12.6; 2.54 vs 9.04 det-s |
| Arrangement search (4 arrangements) vs `A_s`, AG M/L | XL −1.5 to −2.0 | P6: best of 4 random −1.87 [−3.00, −0.83]; best of 6 −2.20 |
| Seed search 2 → 1 per arrangement | XL −0.5 to −1.0 (smaller than round 2: arrangements already diversify) | P1b K4−K1 −2.07 (flat) |
| Label refinement at λ = 1, M/L | XL −0.3 to −0.8 (L −0.8 to −1.4) | P4 greedy headroom 0.32–0.61 per circuit, without re-routing |
| Rows (noorder + norailrow) | X +3, B +24; τ_y −0.35 when removed | P2: X +3.20, B +24.5; τ_y 0.436 → 0.057 |
| Row alignment across blocks | τ_y +0.2 to +0.3 over local leaf rows (to the flat level 0.53) | P2: block-wise τ_y 0.232 (LLM blocks) / 0.439 (I6) vs flat 0.531 |
| Gate-side heuristic | X +2.5 (L +4), B +10 when removed | P2: +2.47 [+1.33, +3.73] |
| Implied bulk | B +8 when removed; V −33 pp at the ladder | P5: +8.0 [+5.7, +10.7]; 20/30 vs 30/30 |
| Symmetry (block-local) | MP gain to be measured (gold pending); XL cost 0–1.6, B cost 2–5 | T8, P2 (cost side only) |
| LLM direction vs SignalFlow direction | τ_x +0.15 to +0.30 | P2/P6: +0.24 (flat), +0.31 (block-wise) over drawings whose direction comes from structure |
| LLM arrangement vs structural arrangement | τ_x +0.3 to +0.5; τ_mean +0.10 to +0.20; XL −0.7 to 0 | P2: τ_x +0.50 [+0.31, +0.67], τ_mean +0.15; AG X −0.70 n.s. |
| LLM arrangements vs random/beam arrangements at equal K | XL −0.5 to +0.5 (sign unknown); τ +0.1 to +0.2 | P2 + P6 (one LLM arrangement vs best of 4 random: not measured on the same pool) |
| Whole method vs round-2 ANCHOR, AG M/L | XL −4 to −6 | composition of the rows above (not additive; to be measured) |

---------------------------------------------------------------------------------------------------------------------

## 8. How this answers U3

- Every kept component acts on the output in a way a drop-one ablation can see, on an outcome fixed now, measured
  against geometry or designers, never against our own convention score.
- Components that are inactive (HPWL flip search, islands) or net-harmful on the headline (0.3-weighted labels, the
  soft LLM plan, LLM rails/pairs in the flat model) are removed rather than defended.
- The LLM is kept where it carries information the engine lacks — signal direction, functional arrangement, designer
  pairing — and is consumed by components whose effect cannot be undone by the LLM's weak spatial reasoning: a mirror,
  an order, a band, a pair list, each evaluated by the verified router against a matched zero-LLM generator.

---------------------------------------------------------------------------------------------------------------------

## 9. Risks and fallback if the LLM does not win on development data

| # | Risk | Likelihood / impact | Mitigation |
|---|---|---|---|
| 1 | The P7/P2 τ gains shrink under C-raw (no title, shuffled lines, renumbered names) | medium / high | first development pass (10-19/20) re-measures exactly this; the subset analysis (LLM order independent of line order: τ_x +0.52) suggests most survives |
| 2 | LLM arrangements are designer-like but not better XL proposals than random/beam at equal K (H-LLM-XL fails) | high / medium | H-LLM-τ is the second pre-declared route (XL non-inferior); fallback ladder below |
| 3 | Selection by S picks zero-LLM-like arrangements on crossing-heavy circuits and erases the τ gain | medium / medium | all four ANCHOR arrangements are LLM-ranked (primary, two alternatives, structural last); ε = 0.5 tie-break to the LLM primary; τ is reported for the selected drawing only |
| 4 | Block-wise drawings lose τ_y or grow in area (+35% in I6's probe) | medium / medium | row alignment across blocks (row 3a); area guardrail +40%; bands use the vertical space |
| 5 | Designer gold is thin before the freeze (LTspice single author; NSX-dev-B size; ALIGN `.const.json` only after the WP-I mirror) | medium / high | LTspice core 46: Δτ ≈ 0.06 detectable at 80% power (paired SD ≈ 0.2); if MP gold is missing on 10-26, symmetry keeps "convention, cost stated" and the MP claim moves to NSX-v1 only |
| 6 | Label refinement is null (A1 fails) | medium / low | remove labels (wires, rail glyphs, port terminals); XL unaffected; U3 satisfied by removal |
| 7 | Symmetry fails A2 (XL cost > 0.5) | medium / medium | soft symmetry with W_SYM set once on AG-dev; else hard only for diff/cross-coupled pairs; cost reported |
| 8 | Prompt over-fitted to development sets | medium / high | ≤ 4 versions, fixed selection rule, logged reasons; NSX-v1 and AG-test untouched; C-anon activity check |
| 9 | Runtime of K = 8 routed candidates on L/XL | medium / medium | leaf cache (CP-SAT once per partition), parallel candidates, claims ≤ 45 devices, T reported |
| 10 | Probes are single-seed, round-2-engine numbers under heavy load | certain / medium | D1 re-measures every row with three seed blocks on the r3 engine before any decision |

**Fallback ladder for the LLM (development data only; each step is tried only if the previous one fails A3 by 10-23;
decided by 10-26):**
1. **Proposal filter.** The zero-LLM generator produces 12 arrangements; the LLM sees their summaries (block order,
   bands, adjacency) and picks 3 to route. Matched K. Tests whether the LLM is a better ranker than generator.
2. **Semantic default.** The LLM primary arrangement is used for all seeds; the structural default competes as one
   candidate; ε tie-break. Credit only on τ (H-LLM-τ) with XL non-inferior.
3. **Direction and pairs only.** The LLM declares `signal_in`/`signal_out` and matched pairs; arrangements are zero-LLM.
   Credit on τ_x (row 15a) and MP (row 15c).
4. If none of 1–3 passes A3 on development data by 10-26, the design is wrong under U3 and the lead escalates to the
   user with the development table before the freeze. The honest options are (a) keep the LLM step with its measured
   null effect stated, or (b) remove it. Neither is chosen silently, and no confirmatory data is used to choose.

---------------------------------------------------------------------------------------------------------------------

## Appendix A. Probes (server `/media/lenovo/data2/netlist2schematic/r3/methodC/`)

Run with `bash run.sh <script>` (dev checkout on PYTHONPATH; `N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1`;
`n2s.llm._call` replaced by a function that raises, so only cached responses are replayed; `N2S_ABL=noislands` for
P2/P5/P6 as a rule-L1 stand-in). Load 80–140 on 40 cores during the runs.

| Probe | Script | Output | Content |
|---|---|---|---|
| P1 | `C_p1_logs.py` | `C_p1_logs.out` | (a) LLM intent channels at seed 0 from saved pool logs (AG-dev, AG-test, ALIGN, LTspice); (b) pool re-selection at λ = 1 vs Rules-BoN; (c) T8 ablations with Lw |
| P1b | `C_p1b_search.py` | `C_p1b_search.out` | Rules-BoN pools: K 1 vs 4, held-out terms |
| P2 | `C_p2_components.py`, `C_p2_analyze.py` | `C_p2.jsonl`, `C_p2_final.out` | component ablations (nosym, norows, orientation levels, crossing-proxy flips), I6 flat vs block-wise vs block-wise with LLM blocks, cached LLM plan replays; AG M/L (30) and LTspice original/shuffled (54 + 54), τ and LLM-direction τ |
| P4 | `C_p4_bridge.py` | `C_p4_bridge.out` | crossing concentration per wire run; greedy label/bridge headroom at λ = 1 |
| P5 | `C_p5_bulk.py`, `C_p5_an.py` | `C_p5_bulk.jsonl`, `C_p5_an.out` | implied bulk vs 4-terminal MOS on the same placement (AG S/M, 30) |
| P6 | `C_p6_arrange.py`, `C_p6_an.py` | `C_p6_arrange.jsonl`, `C_p6_an.out` | 6 block orders on the same leaves (AG M/L 30, LTspice 54); LLM and name direction rules |
| P7 | `C_p7_leak.py` | `C_p7_leak.out` | LLM block order / sketch columns vs line order vs designer x (LTspice) |

**P1a** (same LLM response, seed 0; Δ = row − column):

| Run | Contrast | X | Lw | XL | B |
|---|---|---|---|---|---|
| AG-dev (90) | labels-only − default | −1.89 [−3.30, −0.67] | +3.61 | **+1.72 [+0.44, +2.88]** | −7.47 |
| AG-dev | full plan − labels-only | **+1.89 [+0.69, +3.15]** | +0.39 | +2.28 [+1.10, +3.54] | +5.67 [+2.58, +8.94] |
| AG-dev | roles − labels-only | +0.42 [−0.63, +1.49] | +0.70 | +1.11 | +3.71 |
| AG-test (90) | labels-only − default | −1.57 [−2.27, −0.91] | +4.26 | +2.69 [+1.86, +3.69] | −6.72 |
| AG-test | roles − labels-only | +1.32 [+0.36, +2.32] | +2.02 | +3.34 | +1.94 |
| ALIGN (33) | labels-only − default | −2.18 [−4.88, −0.33] | +4.82 | +2.64 [+1.15, +4.61] | −4.52 |
| ALIGN | full plan − labels-only | +0.85 [−1.03, +2.70] | +3.24 | +4.09 [+0.67, +8.82] | −2.45 |
| LTspice (52) | labels-only − default | −0.13 | +0.96 | +0.83 [+0.27, +1.60] | −1.31 |

**P1b** selected XL — ANCHOR w = 0.3 / ANCHOR w = 1.0 / Rules-BoN: AG-dev 8.77 / 8.23 / 6.89; AG-test 8.88 / 7.50 /
6.17; ALIGN 10.61 / 9.33 / 8.12; LTspice 1.10 / 0.42 / 0.35.

**P1c** (T8 with Lw, 45 AG-dev circuits, separate processes): ANCHOR nosym X 0.00, XL −0.47 [−1.22, +0.20], B −2.04
[−3.58, −0.69]; noflip XL +0.09; noislands −0.31; norrr +2.62 [+1.73, +3.60]; nocap +0.58 [+0.16, +1.09]; nohint +0.31.
Rules nosym −1.40 [−2.96, −0.20] (B −3.64); noislands −0.18; norrr +4.22.

**P2 means** (seed 0). AG M/L (n = 30): X / B — full 13.43 / 73.0; nosym 11.87 / 68.0; norows 16.63 / 97.5; gate side
none 15.67 / 83.1; heuristic only 13.20 / 73.3; F6 12.93 / 77.0; H6 9.80 / 64.4; H6llm 9.10 / 69.2. LTspice: §2.1.

**P4** (greedy upper bound at λ = 1, no re-routing; mean XL gain per circuit, labels + bridges): A3_test Rules-BoN 0.32
(L tier 0.83), ANCHOR 0.29; A3_dev Rules-BoN 0.61 (L 1.43), ANCHOR 0.34; ALIGN Rules-BoN 0.48. Share of crossings on a
wire run with ≥ 3 crossings: 0.14–0.24.

**P6** (same leaves, 6 orders). AG M/L (n = 30): X spread 4.03; rev − role −0.30 n.s.; mean(random) − role −0.27
n.s.; best of 4 random −1.87 [−3.00, −0.83]; best of 6 −2.20 [−3.27, −1.23]; B best of 6 −3.27 [−5.10, −1.77].
LTspice (n = 54): X best of 6 −0.11; B −0.91.

**P7** (LTspice, 53 cached plans): τ(line order, designer x) +0.417 [+0.293, +0.530]; τ(LLM block order, designer x)
+0.687 [+0.588, +0.779] (46 plans with full block coverage); τ(LLM block order, line order) +0.522; τ(LLM sketch cols,
designer x) +0.682; on the 10 circuits with |τ(LLM order, line order)| < 0.3: LLM +0.523 [+0.226, +0.798] vs line
+0.083 [−0.063, +0.232]. 38/53 plans declare both inputs and outputs.
