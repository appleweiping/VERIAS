# METHOD_V3 — ANCHOR round-3 method: verified arrangement search with LLM semantic proposals

Date: 2026-10-14 (night); **revision 2, 2026-10-15**, after the M3 review (15 must-fix, 10 should-fix items; see the
revision log at the end). Author: method architect, round 3.

## Current execution addendum — R3b, 2026-10-16

The body below preserves the historical R3 specification and research schedule. For the user's current bounded
ALIGN comparison, the implemented protocol is [R3b preregistration](../../results/round3b_final/PREREGISTRATION.md)
and `scripts/run_align_final.py`. The following changes supersede the old budget/control/selection rules for
that runner only. Omitting `unique_budget` in `n2s.search.run_arrangement` retains the historical runner.
The current implementation is frozen at `825cbc2`; the complete integration selection passed 1004 tests,
with 2 legacy skips and 1 XPASS ([acceptance record](../../results/round3b_acceptance/README.md)).

* **Actual unique budget.** Each primary arm targets 24 distinct routed outcomes, requiring both a new
  placement/effective-label-set key and a new routed drawing hash. A distinct failed-verification outcome counts
  as spent work. Duplicates, rollbacks and proxy-only lookahead cannot fill the target; all attempts remain logged.
  Admission stops at 256 attempts or 900 seconds, with a 1020-second process deadline. Equal-budget comparisons
  require both arms to reach 24 and verify; target shortfalls remain explicit, not silently rescaled successes.
* **Independent strong control.** The control loads no model plan and does not match model-selected edit counts,
  order or direction. Both arms have the same legal grouping/order/band/mirror/satellite/soft-pair/move/label
  space and protected constraints. A deterministic common refill grammar is bounded sampling, not exhaustive
  coverage. Initial model proposals and control proxy/partition proposals differ; their actual survival into
  placement and unique routed candidates is recorded. Input deduplication includes real stage bindings,
  hard/soft fingerprints and seed.
* **Preservation versus geometry.** The emitted-file semantic gate remains mandatory. Actual G1–G6 visibility
  is reported separately and its thresholds are unchanged. The shared quality filter first fixes the minimum
  hard-defect level and K/S anchor, limits increases to J by max(2, ceil(0.2 J)), Lw by 2, area by 2×, WL by
  1.5×+200 and bends by 1.5×+4, then prefers fewer severe defects, original K, warnings and the existing S/tie
  rule. J still equals X + Lw. This limited geometric preference is not an electrical-equivalence proof or a
  professional-reader result.
* **Production attachment contract.** Satellite `side` accepts left/right (L/R), relative to host-local coordinates
  before host-block or final-direction mirroring. Vertical placement uses the arrangement's top/bottom bands.
  Valid attachments take precedence over the attached block's arrangement fields; unknown sides reject only
  the attachment and retain valid bands. Raw values, reasons and effective per-proposal placement are logged.
  This clarification changes the production prompt; the historical probe/cache oracle is retained separately.
* **Formal evaluation status.** `formal_v4` completed the 12-case × two-layout-seed × two-arm matrix (48 jobs)
  and 12 rule diagnostics. All primary jobs reached N=24 and pass actual raw/display preservation and full
  visibility. The defaults give 12/12 preserved and 11/12 visible; the independent 120-file audit gives
  120 preserved, 118 visible and 60/60 display junction checks passed.
  Its twelve fresh responses contain ten valid plans and two output-length failures.
  One frozen `deepseek-flash` response per circuit is shared across its layout seeds, with thinking
  enabled, high effort and a uniformly fixed 16384 output-token cap. The seeds measure search variation, not
  stochastic model-response variation. Mean J is 4.833 model versus 4.958 strong control (4 wins / 19 ties / 1 loss),
  with higher final display bends (34.417 versus 32.500). Search wall averages about 94 seconds in both arms,
  excluding HTTP; no speed benefit is established. See the [reviewed report](../../results/round3b_final/REVIEWED_RESULTS.md).
  Six separate latency-budget jobs all verify and are visible; four reach N=48, while two 5T runs exhaust at
  44/48. Additional no-model search improves ring J to 0/1 versus model 1/2, limiting a general superiority claim.
  The [independent consumption audit](../../results/round3b_final/CONSUMPTION_AUDIT_v4.json) follows 23 valid proposals
  into 54 unique candidates and eight selected model-proposal lineages. Formal model soft-edit lists are empty;
  only separate regression evidence exercises that mechanism, not a demonstrated model soft-edit benefit.
  Interrupted `formal_v2`/`formal_v3` outputs remain defect diagnostics; none are reused in the final primary matrix.
  Historical R2/R3 tables, bug replays and DEV4 diagnostics do not establish a new final LLM advantage.

Implementation acceptance is separate: the [complete public VCO hierarchy](../../results/round3b_hierarchy/README.md)
passes all 27 actual pages, visibility and parent-child composition. [Native hierarchy evidence](../../results/round3b_native/README.md)
includes actual xschem netlisting, numeric-reference Netgen MATCH and 1,151 level-1-model simulation comparisons;
the raw symbolic-hierarchy Netgen limitation is retained. [Virtuoso](../../results/round3b_virtuoso/README.md)
has measured-master geometry adaptation and verified offline handoff packages, but no configured native
Virtuoso/PDK environment or actual native acceptance. These engineering checks remain separate from the
bounded model comparison and do not activate the larger AG/NSX schedule below.

## Historical specification

**Historical status.** This was the final method specification that `ROUND3_DECISIONS.md` U3 called for.
- **Precedence:** `ROUND3_DECISIONS.md` > this file > `ROUND3_PLAN.md`.
- **What this file governs:** the method, its components, the primary outcomes (§4), the development data and its
  splits (§4.4), the zero-LLM control family (§5), the development protocol up to the 10-28 freeze (§6), the
  work-package changes (§7) and the LLM budget (§8).
- **What it leaves to the plan:** the IR, the verification contract, the I/O work and the NSX protocol, unchanged
  except for the pre-registration amendments in §7.4.

**Inputs.**
- Proposals A, B and C: `refine-logs/round3/method_proposals/{A,B,C}.md`, with probes under `r3/method{A,B,C}/`.
- Two judge reports, with probes under `r3/judge1/` and `r3/judge2/`.
- The M3 review, with probes under `r3/m3review/`; facts re-checked for this revision under `r3/m3v3rev/`.
- The I3, I6 and I8 designs.

**How this file was written.**
- No LLM or VLM call was made.
- No git operation was run.
- Nothing in `dev/`, `runs/` or `cache/` was touched. The dev code was imported read-only (`python -B`, no bytecode).
- Every probe number quoted below was re-read or re-run on the server for this revision.

**Notation.**

| Symbol | Meaning |
|---|---|
| J | X + Lw: crossings plus wire-replacing label symbols. A symbol counts exactly like a crossing. Headline |
| K | selection key J + 5·hard (hard = ownership/collision terms; 0 on almost every verified drawing) |
| S | secondary key K + 0.2·B + 0.001·WL + 1e-6·area; it only orders drawings of equal K |
| J′ | J + G_nr, where G_nr counts rail glyphs on non-supply rail nets (DC bias sources) drawn with ≥ 2 glyphs. Guard only |
| XL | the 46–72-device tier only, never "X + Lw" |
| B | bends |
| τ | Kendall τ-b against a designer drawing, as the mean of the axes; τ_x and τ_y are always reported. Chance level is exactly 0 |
| MP | mirrored-pair F1 |
| V, V_ind | `verified` rate (our contract); netgen L1 agreement of the drawing's extracted netlist with the source (independent) |
| R_eff | effort-seconds: det_sum + n_eval·t̃_eval(tier) + t_prox + max(0, llm_latency − llm_overlap_s) from logged counts |
| Δ | paired mean [95% bootstrap CI by circuit], followed by better/worse counts where available |
| T / C / H | tuning set, decision set, sealed E3 holdout of the development data (§4.4) |
| Z\*_J, Z\*_τ | the strongest zero-LLM comparator for the J route and for the τ route (§5.2) |

---------------------------------------------------------------------------------------------------------------------

## 0. Decision summary

1. **One mechanism.** ANCHOR-v3 draws every circuit as the best *verified* candidate of a search over **functional
   arrangements × seeds**, followed by route-only placement moves and a label stage.
   - An arrangement is a partition of the devices into blocks that are unions of conflict-free I6 stages, a
     left-to-right order, a band per block, a mirror per block, satellites, and a signal direction.
   - Every candidate is placed block-wise, with rows aligned across blocks, then routed by negotiated rip-up and
     reroute, verified on the emitted file under the plan's contract, and ranked **lexicographically by (K, S)**.
   - Every move and label edit is accepted iff ΔK < 0, or ΔK = 0 and ΔS < 0. A label symbol therefore costs exactly
     one crossing in acceptance and in selection; the bends a removed wire carried can never pay for a crossing (E19).
2. **The LLM's job is semantic proposals only.** It answers three questions from the C-raw netlist plus computed
   structure:
   - which functional blocks exist, and how a designer would arrange them (a primary arrangement plus ≤ 2
     alternatives);
   - where the signal enters and leaves, and which ports or sources carry signal rather than bias or clock;
   - which *soft* recognizer pair candidates to draw mirrored, and which not to. Hard pairs are outside its reach.

   Its proposals compete inside the same verified pool as zero-LLM proposals. The LLM no longer picks labels, adds
   pairs, writes rows/cols/relations/rails, edits geometry, or titles containers (titles are I6 role words in both
   arms).
3. **The LLM is credited only against the strongest zero-LLM controls, under the same §4.5 rule as every component.**
   - The zero-LLM generators now cover every field the LLM can set: a satellite and band rule (M17), proxy-ranked
     arrangements (`prox`), and level-ordered arrangements (`zlo`, `zlm`). A test enforces equal field domains.
   - Both arms refill duplicates and short plans from one shared reserve stream, so neither pool is a two-generator
     mixture that the other lacks.
   - In credit runs the twin applies a matched zero-LLM pair edit, so both arms have identical hard-pair sets and
     equal numbers of soft-pair edits.
   - J route: against Z\*_J, the family member with the lowest mean J on C's G panel (≥ 3 stages). τ route: against
     Z\*_τ, the member with the highest τ on T among those J-non-inferior to ANCHOR on T, fixed on 10-23 before C.
4. **Every component has a pre-declared primary outcome that the method does not score against itself, a drop-one
   ablation and an acceptance rule** (§3, §4.5).
   - Search components are tested against **reassigned-budget** ablations at E = 28, never by simply removing
     evaluations.
   - The (K, S) objective (M13) is the definition of the headline, not a removable component.
   - Outcomes that our own gate decides (V) are also measured independently with netgen L1.
   - A component that fails gets **one** pre-declared redesign. If it fails again it is **removed** on 10-27.
5. **Primary outcomes, fixed now** (§4.1): X, J (headline), B, designer agreement (τ against designer drawings; MP
   against designer drawings and ALIGN `.const.json`), V (intent-to-treat; V_ind alongside) and runtime (det-s,
   evaluations, R_eff, wall time per stage in a quiet window, time to the first verified drawing). J′ is a guard.
6. **Development data are re-split** (§4.4), because the round-3 probes exposed the old decision set (E21).
   - **T (tuning)** = every exposed circuit: AG-dev, ALIGN, LTspice, plus a hash third of the NSX-dev pool P0.
   - **C (decisions)** = **AG-fresh-C** (90 AnalogGenie circuits drawn now, disjoint from AG-dev/AG-test by id and WL
     hash) **+ NSX-dev-C** (the other two thirds of P0, plus NSX-dev-B).
   - **H** = AG-fresh-H, 30 circuits sealed for the E3 option only.
   - MP decisions keep an MP-only exception for ALIGN/LTspice, on which MP was never computed (§4.4).
   - Reference drawings are accepted automatically by a pre-registered rule, since U2 removed the raters.
7. **Engine.** The C decisions run on the **probe engine** (committed now). The production r3 engine must pass a
   decision-transfer re-run and a prompt-hash gate before the freeze; the freeze may move to 10-29 12:00 at the
   latest, with untransferred components reverted (§6.1).
8. **The odds, stated now.** J route about 15–25%; τ route about 10–20% if the τ route is decidable on C at all
   (it needs ≥ 20 accepted NSX-dev-C references); either route about 20–35%. On NSX-v1, power for a J effect of
   −0.3 to −0.5 is about 30–45%.
   - **Because a null result is the more likely outcome, the user's escalation choice (D-M3: E1, E2 or E3) is needed
     now, by 10-16**, before any C result exists. On 10-26 the pre-chosen option is executed; nothing waits for a
     decision under time pressure.
9. **Plan impact** (§7): about +14.5 agent-days gross (including a now-explicit probe-engine package of 3.0), about
   −6.0 of offsets (retired I3 label work, U2 study work, probe code reused as production skeletons), so about +8.5
   net. It is not on the WP-A critical path; it needs one dedicated method agent from 10-15 to 10-27 and the five
   feasibility conditions F1–F5 (§6.6).
10. **LLM budget** (§8): about $24 for development (hard cap $25, D-M1) plus about $29 confirmatory, against the
    plan's ≈ $35 planner items it replaces. The total is ≈ $53 plus a ≥ $13 reserve, under the $75 cap.

### 0.1 Provenance: what was taken from each proposal and review

Judge scores, as (LLM beats strong controls, every component effective, integrity, feasibility, story):

| Proposal | Judge 1 | Judge 2 | Adopted | Rejected |
|---|---|---|---|---|
| A — LLM-guided verified search | 3 / 5 / 6 / 7 / 4 | 4 / 6 / 7 / 5 / 5.5 | Z-twin with latency conversion; route-only move search; congestion-ordered label greedy at λ = 1; no LLM labels; no LLM-added pairs | LLM repair call; tie-break on exact `sel` ties (inactive); `10·(1 − conv)` in the score |
| B — LLM stage plan executed block-wise | 4 / 5 / 5 / 6 / 7 | 2.5 / 4.5 / 4 / 5.5 / 6 | block-wise execution; global rows; `attach_to` satellites; the ordered satellite merge (now a zero-LLM rule, M17); chunked prompts above 60 devices; anytime rule candidate; containers with level-2 check | the guard that admits +10% X; device-level LLM partitions; the synthetic-chain evidence; the claim based on τ vs Z1; per-block routing inside the method |
| C — component audit and arrangement search | 4 / 8 / 7 / 4 / 6 | 4.5 / 8 / 7.5 / 5 / 7 | **backbone**: arrangement × seed pool, no convention term, drop-one acceptance with activity and scope checks, removal list, stage-union blocks | ε = 0.5 tie window (wider than the 0.27 margin); asymmetric tie-break; bridge labels; 4 prompt versions |
| Judges | — | — | Z-src as a mandatory control; tie-break on equal integer J with a bends cap, applied symmetrically to both arms; zero-LLM alternative partitions; leave-one-out rule; T/C split; escalation | — |
| M3 review (rev 2) | — | — | lexicographic (K, S) acceptance and selection; matched pair verdicts; zero-LLM satellite/band rule; proxy ranking; level-ordered comparator for τ; shared reserve stream; full §4.5 rule for credit; L-rows before credit; fresh decision data; automatic reference acceptance; probe engine for C with decision transfer; compute re-estimate; D-M3 now | — |

---------------------------------------------------------------------------------------------------------------------

## 1. Evidence the design rests on

All numbers are development data on the round-2 engine with I6 prototypes, single-seed pilots, and cached round-2 LLM
answers whose prompts saw titles and the original line order. Every number is re-measured under §6. All of these
circuits are now in T (§4.4); none of them decides anything.

| # | Fact | Number (source) | Consequence |
|---|---|---|---|
| E1 | Under J, every round-2 LLM row is the worst engine row on every development set | `agent_labels` J 8.77 vs Rules-BoN 6.89 (AG-dev); 10.61 vs 8.12 (ALIGN); 1.10 vs 0.35 (LTspice) (A P0a, C P1b) | the round-2 LLM design is wrong under U3 |
| E2 | LLM label priors carry no information at weight 1 | single labels lower J on 26/254 = 10.2% of LLM-proposed nets vs 90/791 = 11.4% of the others; the LLM set applied as-is costs +3.63 [+2.53, +4.75] (A P1) | **the LLM never picks labels** |
| E3 | LLM geometric hints as soft CP-SAT terms hurt | pairs +2.13 [+0.60, +3.70] J; full sketch +2.33; labels removed, AG M/L soft plan X +13.0 [+7.6, +19.2] (A P2, C P2) | no LLM rows/cols/relations/rails/pairs into CP-SAT |
| E4 | LLM-added pairs are the damage | LLM 5.2 pairs per circuit vs recognizer 2.47 (AG-dev M) (A P2b) | the LLM may only edit soft recognizer candidates |
| E5 | Block-wise placement on I6 stages beats flat | X −3.13 [−5.20, −1.37] (20/5), B −12.6, 2.54 vs 9.04 det-s, AG M/L n = 30 (C P2, re-verified by judge 2) | default placer |
| E6 | Block order is a large free parameter; the I6 role order is no better than random | X spread 4.03 per circuit over 6 orders; mean(random) − role −0.27 n.s.; best-of-4 random − role −1.87 [−3.03, −0.83] (C P6); a third of the random orders were duplicates | arrangement search with deduplication |
| E7 | A source/port-BFS order (Z-src) is a strong zero-LLM generator **on X** | ZS − role order X −1.72 [−3.08, −0.48]; ZS − best-of-4 random +0.44 [−0.68, +1.56], AG M/L n = 25 (judge 2 `j2_ag.out`) | ZS is the default arrangement and the core of the twin |
| E8 | **Z-src matches the LLM on designer order only as a prediction; as realized, ZS loses level order in x** | Prediction only: τ_x BFS-from-sources 0.672 vs LLM block order 0.687, paired −0.026 [−0.129, +0.087], n = 46 (judge 1). **Realized drawings** (LTspice, judge 2 `J1_an.out`): τ_x ZS 0.352, LLM 0.586, ZL 0.671. LLM − ZS: τ_x **+0.234 [+0.061, +0.411]**, τ_y **−0.208 [−0.317, −0.095]**, τ_mean +0.012 [−0.091, +0.118]. LLM − ZL: τ_x −0.085 [−0.191, +0.022], τ_mean −0.000; but ZL costs X on AG M/L (14.60 vs ZS 7.92). LLM − (ZS or ZL picked by score): τ_x +0.084 [−0.054, +0.222] | the realized τ_mean parity hides an x/y trade. Once M3 aligns rows for every arm, an LLM−ZS τ win would come from ZS's realization, not from information the LLM has. The τ route must therefore beat a **level-ordered, J-competitive** zero-LLM member (`zlo`, `zlm`, Z\*_τ), not ZS |
| E9 | The LLM's only plausible edge so far is pool diversity on X | AG M/L, n = 25: min(ZS, LLM) − ZS −1.36 [−2.44, −0.48]; mean random second candidate −0.57 [−1.14, −0.13]; difference −0.79 [−1.81, +0.00]; two random candidates −0.92 (`j2_pool.out`) | the J route tests LLM arrangements as pool proposals at matched K, against proxy-ranked, partition and level-order alternatives, with symmetric refills |
| E10 | A single LLM arrangement costs bends against ZS | AG M/L: X +0.88 [−1.12, +3.04], B +4.6 [+0.68, +8.72] (J1) | stage-union partitions, satellites, B guard on the credit test |
| E11 | Seeds saturate | seed 1 reproduces seed 0 on 28/30 S, 9/30 M and 17/30 ALIGN circuits (A P2) | 2 seeds per arrangement; diversity comes from arrangements; duplicates refilled from a shared reserve |
| E12 | Route-only moves are cheap and strong from one placement | ΔJ −2.70 [−3.73, −1.83] at ≤ 30 evaluations (25/0/5); bends +1.17 [−0.90, +3.23] (A P5, re-verified) | move stage, tested against a reassigned-budget row |
| E13 | A label greedy under J pays on M/L | ΔJ −1.31 [−2.02, −0.76]; L tier −2.97 [−4.80, −1.57]; S 0.00; gains sit on `chan`/`fb` nets (30/41) (A P1) | label stage at λ = 1 with structural eligibility and J-first acceptance |
| E14 | Kept conventions show effects | RRR removed J +2.62 [+1.73, +3.60]; rows removed X +3.20 [+0.33, +5.90], B +24.5, τ_y 0.497 → 0.098; gate-side heuristic removed X +2.47 [+1.33, +3.73]; implied bulk removed B +8.0 [+5.7, +10.7] and V 20/30 vs 30/30 (C P1c/P2/P5) | keep; strong-prior rows run on one seed block |
| E15 | Some components are inactive or harmful | HPWL gate-side local search identical on 28/30 AG and 54/54 LTspice; islands ±0.04; hard symmetry: removing it gives X −1.57 [−3.37, −0.10] and B −5.0 (C P2) | remove now, or redesign (§3.3). Every symmetry edit lowers X, so pair verdicts must be budget-matched across arms |
| E16 | Global rows recover τ_y across blocks | LTspice τ_y +0.29 [+0.18, +0.40], −2.2 bends, −32% area; but AG L LLM partition X +1.6 [+0.4, +2.8] (B P3/P1c) | row alignment by current-flow level, with a size switch as its redesign |
| E17 | B's XL crossing win is fragile | GMR 0.821 [0.664, 0.994] → 0.889 [0.777, 1.025] without `al_unity_gain_buffers`; sign test 13/20, p = 0.26 (`j2_loo.out`) | no XL claim; leave-one-out rule (§4.5) |
| E18 | Integer-J ties at the pool optimum are frequent; exact `sel` ties are rare | 38/90 vs 5/90 (A's AG-dev pools; judge 1 `j1_ties.sh`). **Caveat:** measured on pools before moves and labels; in v3 labels apply only to the best candidate, which makes ties rarer | tie frequency re-measured in iteration 0; M15's redesign breaks ties before the label stage |
| E19 | **Under S = X + Lw + 0.2·B, a label is not priced as one crossing** | AG-dev S–L `singles_R0` (A's probe): of 217 single-net label edits that lower S, 45 (21%) raise J by up to +2 (ag1028 net30: ΔJ +2, ΔB −13, ΔS −0.6), 59 leave J unchanged, 113 lower J. On the 10-placement pools, argmin S has higher J than argmin J on 16/60 M/L circuits (mean +1.50, max +4) (`m3review/lab_s.py`, `sel.py`, re-run) | lexicographic (K, S) acceptance and selection |
| E20 | **B's ordered satellite merge is a zero-LLM rule that pays** | AG-dev L, n = 30, applied to LLM stages: bends −2.8 [−5.1, −0.5], X −0.6 [−1.7, +0.4], routing time 29 vs 57 s (B.md probe table, `p1*_devL`) | the satellite rule is applied to every zero-LLM generator (M17); otherwise satellites would be an LLM-only feature |
| E21 | **The round-3 probes exposed the old decision set** | probe ids: 106 AG (all 90 AG-dev S–L in `A_probe_ag_main_sl`, 16 XL in `p2_xl`), 33/33 ALIGN, 52/54 LTspice (`m3review/probe_cov.py`, re-run). No probe computed MP (no MP output in `r3/method*`, `r3/judge*`). NSX-dev untouched | exposed circuits move to T; C is drawn fresh (§4.4) |
| E22 | **Gold for D and MP is not on the server yet** | 0 `.const.json` files under `data/` or `dev/`; `data/raw/align_examples` holds 39 `.sp` only. The I8 reference screen needs 2 raters, removed by U2 | ALIGN-public mirror (WP-I, 10-20); automatic reference acceptance (§4.4) |
| E23 | **Routed evaluations are slower than budgeted** | AG M, under load: median 4.49 s, mean 6.23 s, p90 13.99 s per evaluation (n = 240); flat placement median 68 s (`A_probe2`) | compute re-estimated (§6.2); strong-prior rows on one seed block |
| E24 | **The AnalogGenie pool has ample fresh circuits** | 2,917 circuits after the subckt filter; ag_main 107 and ag_test 90 used; after removing them and every WL-hash duplicate: S 563, M 1,186, L 939 (`m3v3rev/fresh.py`) | AG-fresh drawn now (§4.4) |

---------------------------------------------------------------------------------------------------------------------

## 2. The method: ANCHOR-v3

### 2.1 Principle

*The LLM proposes, the verified search disposes.*
- An LLM output reaches the drawing only as an arrangement that is placed, routed, verified on the emitted file and
  wins on (K, S) against zero-LLM candidates in the same pool.
- The LLM never writes coordinates, labels, rails, container titles or new pairs, never touches a hard pair, and never
  relaxes a check.
- The zero-LLM twin runs the identical code. The *only* differences are the source of the three proposal slots, the
  soft-pair edits on those slots (matched in count in credit runs), the semantic order used by the tie-break, the
  signal direction, and the latency bonus.

### 2.2 Objects (derived analysis objects; no IR or contract change)

```python
# n2s/hierarchy.py (WP-H)
@dataclass(frozen=True)
class Arrangement:
    partition: tuple        # blocks; each block = sorted tuple of I6 stage ids (unions of stages, never device lists)
    titles: tuple           # one I6 role word per block (role of the block's largest stage; ties: canonical order). Both arms
    order: tuple            # main-band block indices, left to right
    top: tuple; bottom: tuple   # blocks in the top / bottom band
    mirror: frozenset       # blocks mirrored horizontally inside their slot
    satellites: tuple       # (block, host_block, side) for blocks with <= 2 non-capacitor devices
    col_mode: str           # 'free' | 'level' (in-leaf soft column precedence by Z-src level; zlo only)
    source: str             # zsrc | zl | zlo | zlm | rand<k> | beam<k> | part<k> | prox<k> | res<k> | llm0..2 | rank<k>
    rank: int               # semantic rank inside its arm (tie-break input)
    def key(self) -> str    # canonical hash (WL tie-breaks); equal keys are one arrangement

@dataclass(frozen=True)
class Direction:
    seeds: tuple            # devices on signal-in nets / sources
    sinks: tuple            # devices on signal-out nets
    source: str             # llm | zsrc

@dataclass(frozen=True)
class PairSet:              # per candidate; logged
    hard: frozenset         # accepted differential / cross-coupled pairs, margin >= 0.5 (M7). Identical in both arms
    soft: frozenset         # W_SYM pairs after the slot's soft edits
    edits: tuple            # (pair, 'drop' | 'add', source = llm | matched)

# n2s/agent.py (WP-J)
@dataclass
class SemanticPlan:
    function: str; signal_in: list; signal_out: list; port_roles: dict      # port/source -> signal|bias|clock|enable|other
    blocks: list; primary: dict; alternatives: list; pair_verdicts: list
    block_words: list       # the LLM's function words: logged for analysis only, never drawn
    status: str             # ok | partial | invalid | cache_miss | timeout
    repairs: dict           # uncovered stages, dropped names, split unions, dropped pairs, hard-pair verdicts dropped, ...
```

### 2.3 Algorithm

```
anchor_v3(c, cfg, arm, match=None):         # arm = "llm" (ANCHOR-v3) or "twin"; match = ANCHOR's per-circuit
                                            # soft-edit counts (credit runs only; None for a standalone twin)
  roles = RoleMap(c, mode="declared")           # WP-H (I6 R0-R3)
  st    = Structures(c, roles)                  # WP-H: joint selection, one partner, banks, margins; M7 hard/soft split
  H     = build_hierarchy(c, st, roles)         # WP-H: stages, bias merge, T_min 2, K_max 16
  z     = zsrc(c, roles, st, H)                 # §2.4: seeds, BFS levels, ZS, ZL, ZLO, ZLM, direction, order, main path
  B     = cfg.budget(tier(c), arm)              # §2.7; the twin carries the latency bonus
  R     = ReserveStream(c, H, z, block=b)       # §2.4: shared by both arms, distinct from every slot generator
  fut   = llm_async(plan_v3(view_craw(c), roles, st, H)) if arm == "llm" else None   # ONE call, overlaps below
  pool  = Pool(c, roles, key=(K, S), gate=verified, ladder=PITCH_LADDER, budget=B, reserve=R)
  pool.add(decorate(z.ZS), pairs=st.default, seeds=B.seeds)    # anytime: first verified drawing before the LLM answers
  if arm == "llm":
      sem = validate_plan(fut.result(cfg.llm_timeout), c, st, H, z)      # §2.5; failure -> status, ITT
      ok  = sem.status in ("ok", "partial")
      A   = sem.arrangements[:3] if ok else [decorate(a) for a in twin_mix(cfg, z, H, k=3)]   # ITT fallback
      P   = st.soft_edit(sem.pair_verdicts) if ok and cfg.L3 else st.default                 # soft class only
      d_sem = sem.direction if ok and sem.direction_ok and cfg.L2 else z.direction
      o_sem = sem.order     if ok and cfg.L4 else z.order
  else:
      A   = [decorate(a) for a in twin_mix(cfg, z, H, k=3)]
      P   = st.matched_edit(match.n_drop, match.n_add) if match else st.default   # lowest-margin drops, highest-margin adds
      d_sem, o_sem = z.direction, z.order
  A += R.take(3 - len(A))                       # short plan: refilled from the shared reserve stream (logged n_refill_short)
  for a in A:
      pool.add(a, pairs=P, seeds=B.seeds)       # P applies to the 3 proposal slots only; duplicates (same placement
                                                # hash) are refilled from R in both arms (logged n_refill_dup)
  pool.move_search(pool.top_distinct(2), E=B.E_move + B.bonus, order="round_robin")   # route-only; inherits parent pairs;
                                                # snapshot logged after 12 evaluations (prefix rows, §3)
  pool.label_stage(pool.best(), E=B.E_lab, space=eligible(c, roles, z))  # greedy, (K, S) acceptance, rule L1
  d = pool.select(tiebreak=lambda x: agree(normalize(x, d_sem), o_sem), bend_cap=2)    # §2.6
  d = normalize(d, d_sem)                       # direction mirror + re-verification on the emitted file
  return emit(d, containers=d.arrangement, titles=d.arrangement.titles)   # I6 role words; levels 1 and 2 checked
```

**`decorate(a)`** (M17; zero-LLM; applied to every zero-LLM generator's output and to the reserve stream, never to an
LLM slot):
- **Satellite rule** (B's ordered satellite merge, E20): each block with ≤ 2 non-capacitor devices attaches to the
  larger block with which it shares the most non-rail nets (ties: nearest in the arrangement's order, then canonical
  order). The side is left or right by the mean x of the host's pins on the shared nets in the host's cached leaf,
  relative to the host's centre.
- **Band rule**: a block whose stages all have the I6 role `bias` or `reference` goes to the bottom band.

**`Pool.add(a, pairs, seeds)`.** For each seed s in {b, b+1} of seed block b:
1. Leaves come from `LeafCache(c, block, pairs_in_block, s, rows_mode, col_mode)`. Each is a per-block CP-SAT with
   budget max(0.3, 0.05·n_b) det-s, the I6 witness hint, and UNKNOWN → retry → `CONSTRUCTIVE`.
2. `compose(leaves, a, align_rows=cfg.rows)` composes the placement (§2.8).
3. `orient_heuristic` sets orientations; the HPWL local search is deleted.
4. The placement is realized, routed by negotiated RRR (4 iterations) and walked up the pitch ladder under the
   `verified` gate.
5. The drawing is keyed by (K, S).

Rules for every candidate:
- Each one is logged with `arr_source`, `arr_key`, `seed`, `K`, `S`, `J`, `J′`, `B`, `verified`, `rung`, `det_s`,
  `pairs_hard_hash`, `pairs_soft_hash`, `n_soft_edits`.
- Changing only the order, band or mirror reuses cached leaves, so arrangement search costs routing, not CP-SAT.

**`Pool.move_search`.** Moves alternate round-robin between the two best distinct placements, in order of crossing
participation (devices and blocks incident to crossing nets first). First improvement under (K, S); every candidate
is re-verified. Moves never call CP-SAT and inherit the parent's pair set. The pool is snapshotted after exactly 12
move evaluations, so the no-bonus twin (Z-twin-E) and the M10/M12 ablations are exact prefixes or extensions of one
run (§3). The move language:
- swap two adjacent main-band blocks;
- move a block to the top or bottom band;
- mirror a block;
- swap two same-kind, non-paired devices in one leaf row;
- swap two symmetric pairs as units;
- flip a non-paired device's gate side.

**`Pool.label_stage`.**
- Candidate nets come from `eligible(c, roles, z)` = `label_space(c, 'g_free')` minus the nets on the Z-src forward
  main path (§2.4). This keeps `lookups_io` = 0 by construction and is the same set for both arms.
- They are ordered by the number of crossings each net takes part in on the current best drawing; ties are broken by
  canonical order.
- Each candidate whole-net label set is re-routed and re-verified, and accepted iff ΔK < 0, or ΔK = 0 and ΔS < 0.
- The stage stops at E_lab evaluations or when no candidate net crosses anything. Tier XL prunes to the 12 most
  congested nets.

### 2.4 Zero-LLM generators and Z-src (exact definitions, pre-registered now)

**Z-src seeds**, in precedence order:
1. All independent sources (`vsrc`, `isrc`), exactly as measured (judge 1 `bfs_allsrc`).
2. Devices on declared input `top_ports` (`direction == in`), excluding ports whose net has the structural role
   `bias_ref` (I3 `struct_roles`, name-free).
3. C-raw only: devices on nets with `classify_port(n) == 'in'`.
4. C-anon fallback: devices on gate-only external non-rail nets that are not `bias_ref`.
5. If still empty: the I6 `SignalFlow` input stages. If none exist: the I6 role order.

Every step is name-free except step 3.

**Construction.**

| Element | Definition |
|---|---|
| BFS levels | hop distance over non-rail, non-body nets from the seed devices; unreached devices get max + 1; both members of an accepted pair take the smaller level (judge 2 `J1_lvl.py::bfs_levels`, verbatim) |
| ZS (default arrangement) | `decorate`(the I6 stages ordered by (mean member level, canonical WL signature)); no mirrors |
| ZL | blocks = BFS levels, accepted pairs atomic, ordered by level; then `decorate`. On AG M/L the undecorated form is worse than ZS (X 14.6 vs 7.92), so it is a generator only |
| ZLO (level-ordered) | the ZS blocks, main-band order by (min member level, median member level, WL signature), `col_mode='level'`: a soft column precedence inside each leaf that places lower-level devices left of higher-level ones, weight equal to one unit of the leaf's per-net wirelength term (fixed now, never tuned); then `decorate` |
| ZLM (merged levels) | consecutive BFS levels merged greedily, left to right, into blocks of ≤ K_max = 16 non-capacitor devices, accepted pairs atomic, ordered by level; then `decorate` |
| Z-src direction | seeds as above; sinks = devices on declared output ports, else on `classify_port == 'out'` nets (C-raw), else the maximum-level devices |
| Z-src forward main path | nets on the shortest seed → sink path in the device–net graph |

**Other zero-LLM generators**, each deterministic given (circuit, seed block); every output passes through `decorate`
before it is placed:

| Generator | What it produces |
|---|---|
| `rand<k>` | uniformly random permutations of the ZS blocks, deduplicated by `Arrangement.key` |
| `beam<k>` | first-improvement neighbours of the current best routed arrangement: block swap, band move, block mirror, satellite on/off. Each costs one routed evaluation from the same slot budget |
| `part<k>` | zero-LLM alternative partitions, all with accepted pairs atomic, K_max 16 and ordered by Z-src level: (i) I6's recorded smallest-margin merge/split alternatives; (ii) agglomerative merging of adjacent ZS stages by shared non-rail nets, down to the median block count the LLM produced on T; (iii) ZLM |
| `prox<k>` | **proxy ranking without routing** (the zero-LLM analogue of "the LLM ranks arrangements"): enumerate ≤ 256 distinct arrangements over cached leaves — main-band orders (all if ≤ 5 blocks, else 64 random plus the 32 adjacent-swap neighbours of ZS), × band of bias/reference blocks {main, bottom}, × mirror subsets of ≤ 2 blocks, × satellites on/off, over the ZS, ZLM and `part`(ii) partitions — compose each without routing and rank by (straight-line crossings of per-net pin MSTs, then inter-block HPWL); return the top k distinct keys. Its CPU time `t_prox` is logged and charged to the arm (§2.7) |

**Reserve stream** `R` (both arms; MF14): `rand` over the decorated ZS blocks with seed sha256(circuit ‖ seed block ‖
"reserve"), skipping keys already in the pool. It is distinct from every slot generator, identical in both arms, and
its use is logged per arm (`n_refill_dup`, `n_refill_short`). A short plan is a logged failure class that prompt
iterations on T target.

**The twin mix** (`cfg.twin_mix`) is the composition of the three proposal slots. Candidates, each filling 3 slots:
- 3 × rand; 3 × beam; 3 × part; 3 × prox;
- part + rand + beam; prox + beam + part; ZLO + ZLM + prox; ZL + 2 × rand.

It is fixed on 10-23 as the candidate with the lowest mean J on T's G panel (ties: mean S).

### 2.5 The LLM role (prompt `PLAN_V3`, one call per circuit, Claude Sonnet 5, T = 0)

**Input (C-raw view, ≈ 3k tokens at 45 devices).**
- The `prompt_netlist` lines, shuffled, with an opaque cell name and no title. The opaque-name guard (I8) applies.
- Declared ports with directions, and the computed rails (RoleMap).
- The I6 stages, one line each: id, devices, structures with margins, role word.
- The stage-level signal-flow edges and feedback edges as computed.
- The **soft** pair candidates (mirror loads, and candidates M7 leaves unenforced) with kinds and margins, and the
  banks. Hard pairs are listed as fixed context, not as questions.

The ZS order is **not shown**. The LLM's arrangements must be independent hypotheses; ZS is already in the pool. No
coordinates of any kind are shown.

**Instruction (abridged; the full text is frozen with its SHA-256 at 10-28).**
> You are a senior analog designer deciding how a transistor-level schematic is **arranged**; never give coordinates.
> (1) Name the signal input and output nets, and classify every port and independent source as signal, bias, clock,
> enable or other. (2) Group whole stages into functional blocks (every stage in exactly one block). Give each block
> one word from {bias, reference, input, gain, load, output, cmfb, compensation, startup, switch, clock, source,
> other}. A block with ≤ 2 devices names the block it sits next to (`attach_to`) and the side. (3) Give the primary
> arrangement: the left-to-right order of the main band, optional top/bottom band per block, optional mirror per
> block. (4) Give up to 2 alternative arrangements a designer would also draw. (5) For each listed soft pair candidate
> say `mirror` or `do_not_mirror`. Do not invent pairs. Answer only with the JSON object.

**Output schema.**

```json
{"function": "str", "signal_in": ["net"], "signal_out": ["net"],
 "port_roles": {"port_or_source": "signal|bias|clock|enable|other"},
 "blocks": [{"id": "B1", "stages": ["S1", "S3"], "function": "input", "attach_to": null, "side": null}],
 "primary": {"order": ["B2", "B1", "B3"], "top": [], "bottom": ["B4"], "mirror": []},
 "alternatives": [{"order": [], "top": [], "bottom": [], "mirror": []}],
 "pair_verdicts": [{"a": "M1", "b": "M2", "verdict": "mirror|do_not_mirror"}]}
```

**Removed from the round-2 schema:** `label_nets`, `rows`, `cols`, `relations`, `symmetry_pairs` (free),
`axis_devices`, `rails`. Evidence: E2–E4.

**`validate_plan`** (deterministic; every repair is logged in `SemanticPlan.repairs`):

| Field | Rule |
|---|---|
| names | unknown stage, device and net names are dropped |
| blocks | must cover the stages exactly once: the first occurrence wins; uncovered stages become singleton blocks, appended by Z-src rank |
| block size | a union above K_max = 16 non-capacitor devices is split along stage boundaries by I6's canonical min-cut on the stage graph |
| orders | must be permutations; missing blocks are appended by Z-src rank |
| `attach_to` | accepted only for blocks with ≤ 2 non-capacitor devices |
| `function` words | logged in `block_words`; never drawn (titles are I6 role words in both arms) |
| `pair_verdicts` | only on soft candidates; verdicts on hard pairs are dropped and counted (`llm_hard_verdicts_dropped`); others are dropped and counted (`llm_new_pairs_dropped`) |
| `signal_in` / `signal_out` | must be non-rail nets, else `direction_ok = False` and Z-src is used |
| invalid plan | parse failure, timeout, `CacheMiss` in offline replay, or stage coverage < 50% → `status = invalid`. All three proposal slots are then filled from `cfg.twin_mix`, and the circuit **stays in the ANCHOR arm** (ITT) |

**Pair verdicts: scope (MF1).**
- They act only on the **soft class**: `do_not_mirror` removes the W_SYM term of a soft pair; `mirror` adds a W_SYM
  term to an unenforced recognizer candidate. Hard pairs (accepted differential/cross-coupled, margin ≥ 0.5) are
  identical in both arms, always.
- They apply only to the arm's **three proposal slots** and to moves and labels derived from those candidates. The ZS
  candidate and reserve refills use the default M7 pairs in both arms.
- **Matched control.** In every credit run the twin applies a zero-LLM edit of the same size to its three proposal
  slots: on circuit c it drops the n_drop(c) lowest-margin soft pairs and soft-enforces the n_add(c) highest-margin
  unenforced candidates, where n_drop and n_add are ANCHOR's validated verdict counts on c (0 on an invalid plan).
  Every other family member in a credit run applies the same matched edit to its non-ZS candidates (C_struct8 and
  C_flat8: the candidates from seeds 3–8). A standalone twin (E1) uses n_drop = n_add = 0.
- L3 is decided before either credit route (§5.3). If L3 is not kept, the verdicts are ignored and both arms use
  identical pair sets everywhere.

**Large inputs.**
- Circuits above 60 devices get a chunked prompt. With genuine `.subckt` hierarchy (C-hier): one call per instance.
  Flat inputs: one call over stage summaries, not device lines.
- These circuits are descriptive only (the scale curve). Claims stay ≤ 45 devices (I6 D10).

**Caching and replay.**
- Calls are keyed by prompt hash. `N2S_LLM_OFFLINE=1` raises `CacheMiss`.
- The model fingerprint is logged per call.
- Development calls use sample id 0. NSX-v1 uses {0, 1, 2} with the cell mean (plan §4.6).
- **Prompt-hash gate (MF10):** the frozen engine must render every T ∪ C prompt byte-identically to the probe engine
  that made the calls (§6.1). The prompt renderer and the stage computation are ported verbatim, with the I6 prototype
  as the oracle.

### 2.6 Selection, tie-break and direction (identical code for both arms)

```
K(d)   = J(d) + 5·hard(d)                                   if verified(d) else +inf
S(d)   = K(d) + 0.2·B(d) + 0.001·WL(d) + 1e-6·area(d)
d*     = argmin over verified d of (K, S)                   # lexicographic: S never trades against K
T(d*)  = {d verified : K(d) == K(d*) and B(d) <= B(d*) + 2} # equal integer K, bends cap +2
choose = argmax over T(d*) of agree(normalize(d, dir), order_sem); then min S; then candidate index
accept an edit (move, label)  iff  ΔK < 0, or ΔK == 0 and ΔS < 0
```

| Part | Definition |
|---|---|
| Lw | wire-replacing label symbols: labels of nets drawn with ≥ 2 label symbols. Rail glyphs and port terminals are not counted (I4 basis) |
| G_nr | glyphs on non-supply rail nets (R2 rails such as DC bias sources) drawn with ≥ 2 glyphs; not in K; J′ = J + G_nr is a guard |
| hard | the plan's ownership/collision hard terms (I1 D5) |
| convention term | **removed**: it scored our drawings against our own recognizer |
| `agree` | Kendall τ-b between the devices' x-centres in the normalized drawing and the semantic rank: ANCHOR uses the block position in the LLM primary arrangement; the twin uses the Z-src level |
| `normalize` | mirrors the routed drawing horizontally iff the mean x of the direction's seed devices exceeds that of its sinks; geometric reflection with text unmirrored, re-verified on the emitted file. X, B and the verdict are unchanged by construction (test) |

Consequences of this design:
- A label symbol costs exactly one crossing in acceptance and selection; bends only order drawings of equal K.
- The tie-break cannot buy a crossing or a label. It can cost at most 2 bends on the circuits where it fires; its
  guard is checked in §3.
- Bends are protected by the B guards of M10, M12 and the credit rule, not by trading them against crossings.

### 2.7 Budgets (fixed now; per circuit; identical for both arms except the twin bonus)

| Item | Value | Unit counted |
|---|---|---|
| Arrangement slots | 4 (ZS + 3 proposal slots), 2 seeds each = **8 leaf-set placements** | leaf-set solves (det-s logged); cache hits are free and logged |
| Arrangement-stage evaluations | 8 (duplicates and short plans refilled from the shared reserve stream in both arms) | routed evaluations: realize + route + verify + score |
| Move stage | **E_move = 12**, round-robin over the top 2 distinct placements | routed evaluations |
| Label stage | **E_lab = 8** on the best candidate after moves (tier XL: 12 most congested nets) | routed evaluations |
| Total | **E = 28** routed evaluations, 8 leaf sets, Q = 1 LLM call (ANCHOR) | — |
| Twin bonus (latency) | ΔE(tier) = ⌊(ℓ̃_LLM(tier) + Δt̃_leaf(tier) − t̃_prox,twin(tier)) / t̃_eval(tier)⌋ extra evaluations, added to the move stage. With the round-2 constants and no proxy: S 73, M 11, L 4 | formula pre-registered; ℓ̃ and t̃ re-measured one job at a time after the freeze (as I3 E_cap) |
| Alternative conversion | ΔK = ⌊(ℓ̃ + Δt̃_leaf − t̃_prox,twin) / (t̃_leafset + t̃_eval)⌋ extra arrangement × seed slots, drawn from the twin mix | reported |

- Δt̃_leaf is the median extra leaf-solve time ANCHOR spends on new LLM partitions over the twin's. It is positive when
  the LLM's partitions miss the cache. t̃_prox is the proxy enumeration time of whichever arm uses `prox`.
- **Conversion choice (fixed 10-21 on T):** the conversion with the lower mean J (ties: S) on T's G panel becomes the
  headline twin, **except** that ΔK is used whenever the median bonus utilization (move evaluations actually spent ÷
  ΔE) is below 50% on T (S8). Utilization is logged per circuit.

### 2.8 Placement, output features and runtime machinery

- **Composition (WP-P).**
  - Main-band blocks are laid left to right with one gap column.
  - Top- and bottom-band blocks sit above or below the x-centroid of the main-band blocks they connect to.
  - Relation devices (Miller capacitors, bias distribution) go between the blocks they join.
  - Satellites are merged into their host leaf with a heavy soft precedence that keeps them on the declared side.
  - Rows are aligned across blocks by current-flow level (`align_rows='flow_level'`): supply-connected devices on the
    top row, ground-connected devices on the bottom row, every leaf row mapped to the global level of its devices.
    Its redesign is a size switch (§3).
- **Containers** (I6 Tier 2) follow the selected arrangement.
  - Each block with ≥ 3 devices becomes a container titled with its **I6 role word** (both arms; the LLM's words are
    never drawn, MF15).
  - Hports are emitted, `quotient_ok` is checked, and genuine `.subckt` instances map to xschem sheets (I7).
- **Per-block routing is not part of ANCHOR-v3** (MF15). It has a measured harm (B: route −30 s [−46, −17], X +2.3
  [+0.9, +3.8]) and no acceptance row. It exists only as the separate mode `anchor_v3_fast` (script-level, not merged
  before the freeze), used descriptively in the 45→160-device scale curve with its X cost printed. No claim uses it.
- **Concurrency.** The LLM call runs while the ZS slot is placed and routed, so the first verified drawing exists
  before the LLM answers. `t_first_verified`, `llm_latency` and `llm_overlap_s` are logged.

---------------------------------------------------------------------------------------------------------------------

## 3. Components, outcomes, ablations and acceptance

**How the table works.**
- Every row is tested on its **scope**: the circuits that contain what the component acts on. τ components (M3, M15,
  M16, L2, L4) have the pre-declared scope "≥ 2 blocks in the selected arrangement" (S2; 38/54 LTspice circuits are S
  tier, where order cannot vary). Out-of-scope circuits must give identical drawings; this is checked on a 20-circuit
  sample and reported.
- **Arm (MF11):** backbone rows M1–M17 are ablated on the **Z-twin** (under E1 the twin is the method, and the code is
  shared). L-rows are ablated on **ANCHOR-v3**.
- **Row cost classes:** *(re-select)* rows are computed from the full run's candidate log at no extra compute;
  *(prefix/extension)* rows reuse the full run up to the 12-move snapshot and add ≤ 20 evaluations; *(1 block)* rows
  have strong prior evidence (E5, E14) and run on seed block 0 only; *(3 blocks)* rows run on all three seed blocks.
- The acceptance rule is the one in §4.5:
  - **activity**: the ablation changes the drawing on ≥ 20% of in-scope circuits;
  - **effect**: the ablation worsens the primary outcome by at least m_k, with a one-sided 95% bound past 0;
  - **no harm**: the ablation does not improve any guarded outcome by more than its margin.
- Primary outcomes on the G panel are measured on C's G panel; τ on C's D panel; MP on C's MP panel. Guards on J, J′
  and B are always checked on C's G panel.
- *Probe status* is development evidence on the round-2 engine (now T data), not a decision.

### 3.1 Search backbone (shared by ANCHOR-v3 and the Z-twin; zero-LLM; ablated on the twin)

| ID | Component and mechanism | Primary outcome (scope) | Ablation (cost class) | m_k | Guards (margin) | Probe status | If it fails |
|---|---|---|---|---|---|---|---|
| M1 | **Conflict-free recognition + explicit roles** (I6: joint selection, one partner, lemma symmetry) | MP F1 on the conflict subset of the MP panel | round-2 recognizer with r2 fallback (1 block) | 0.05 | J 0.27, V 1 pp | r2 INFEASIBLE on 27/27 conflict circuits; I6 lemma feasible 47/47; F6 − r2 flat X −0.35 [−0.70, −0.07] (LTspice) | (contract item) keep the lemma; drop the claim. < 15 in-scope circuits → "insufficient data", kept as a correctness item without an effect claim |
| M2 | **Block-wise placement on I6 stages** (leaf CP-SAT, `LeafCache`) | J (≥ 2 stages) **and** placement det-s | flat CP-SAT, I6 structures, 8 seeds, same moves/labels = **C_flat8** (1 block; 3 blocks if the 1-block CI contains 0) | J 0.27; det-s ≥ 20% higher without it | τ 0.03, MP 0.05, V 1 pp, area ≤ +40% | E5: X −3.13, B −12.6, det-s 0.28× | redesign: flat + contiguity (I6 FC); else flat |
| M3 | **Row alignment across blocks by current-flow level** | τ_y (D panel, ≥ 2 blocks) | local leaf rows (3 blocks; re-compose, no CP-SAT) | 0.03 | J 0.27, B 1.0, area +40% | E16 (global rows): τ_y +0.29; AG L X +1.6 | redesign: size switch (global ≤ 25 devices, local above; switch point set on T); else local rows |
| M4 | **Current-flow order + rail rows inside leaves** | B (all) | M4a `noorder`, M4b `norailrow` (1 block each) | 1.0 | J 0.27, τ 0.03 | E14: X +3.20, B +24.5, τ_y −0.40 | — (expected pass) |
| M5 | **Gate-side heuristic orientation** | X (MOS/BJT whose control net has other pins) | `gate_side=none` (1 block) | 0.27 | B 1.0, τ 0.03 | E14: X +2.47 [+1.33, +3.73], B +10 | — |
| M6 | **Implied bulk + rail glyphs** (I2 `three_terminal_ok`) | B (circuits with MOS); V **and V_ind** | 4-terminal MOS everywhere (1 block) | B 1.0; V_ind 2 pp | X 0.27, J′ 0.27 | E14: B +8.0 [+5.7, +10.7], V 20/30 vs 30/30 (own gate) | the V part is decided on V_ind only; if netgen L1 is not wired into the probe engine by 10-23, M6's V part is "kept by contract, reported" |
| M7 | **Block-local symmetry**: hard only for accepted differential / cross-coupled pairs with margin ≥ 0.5; soft (W_SYM) for mirror loads; axis per (group, block); I6 lemma | MP F1 (MP panel) | symmetry off (3 blocks) | 0.05 | **J 0.27, B 1.0** (equalized, S5), V 1 pp | cost side only: nosym X −1.57, B −5.0 (global hard form); gain side unmeasured (no MP ever computed, E21) | redesign: soft for all pairs (W_SYM set **once** on T); else **removed**, with ANCHOR + sym as a reported NSX arm. **MP panel on C < 15 circuits → "insufficient data": soft for all pairs, W_SYM from T (MF13)** |
| M8 | **Arrangement × seed search** (4 arrangements × 2 seeds) | J (≥ 3 stages) | ZS × 8 seeds (same 8 slots) = **C_struct8** (3 blocks) | 0.27 | V 1 pp, B 1.0, runtime +20% | E6/E11: best-of-4 random − role −1.87; seeds saturate | redesign: beam neighbourhood replaces random in the twin mix; else 1 arrangement × 8 seeds |
| M9 | **ZS slot in the pool** (Z-src anchor; symmetric in both arms) | J (≥ 3 stages) | in **both** arms the ZS slot becomes a fourth slot from the arm's own generator (3 blocks) | 0.27 | V 1 pp | E7: ZS − role X −1.72 | ZS slot replaced in both arms; ZS stays the anytime drawing until the pool holds a verified candidate (S6) |
| M10 | **Route-only move search** | J | **E_move = 0 with its 12 evaluations reassigned** to 6 more arrangements × 2 seeds from the arm's own generator, E = 28 (3 blocks) | 0.27 | **B 1.0, τ 0.03** (block swaps can undo the semantic order) | E12: −2.70 [−3.73, −1.83] from one placement; vs best-of-4 −0.47 n.s.; B +1.17 n.s. | redesign: accept a move only if (ΔK < 0 and ΔB ≤ +1) or (ΔK = 0 and ΔS < 0); else removed |
| M11 | **Negotiated RRR** | X | `rrr_iters=0` (1 block) | 0.27 | V 1 pp | E14: J +2.62 [+1.73, +3.60] | — |
| M12 | **Label stage** (greedy, (K, S) acceptance, λ = 1, eligibility `g_free` minus the Z-src main path) | J (M/L tiers) | **E_lab = 0 with its 8 evaluations reassigned to the move stage** (E_move = 20), E = 28 (extension) | 0.27 | B 1.0, V 1 pp, J′ 0.27; `fb_broken` reported | E13: −1.31, L −2.97 (full `g_free`, measured under J) | redesign: full `g_free` space (A's tested space; `lookups_io` reported); else **labels removed** (wires, rail glyphs, port terminals; ladder fallback labels only) |
| M13 | **The (K, S) objective** (λ = 1, no convention term) | *the objective, not a removable component* | published score 0.3·n_labels + 10·(1 − conv) (re-select) | — | J (holds by construction; reported as a check) | P1b: re-selecting round-2 pools at λ = 1 gains −0.53 to −1.38 J | — . Reported outcomes: τ and MP under both scores (the price, in designer agreement, of dropping the convention term) |
| M14 | **Verification gate + pitch ladder** | V_ind | rung 0 only, round-2 gate (1 block) | 2 pp | — | 12/30 all-4-terminal drawings needed rung > 0 (C P5) | kept by contract; reported. If V_ind is unavailable on C: "kept by contract, reported", no effect claim |
| M15 | **Semantic tie-break** (equal integer K, bends cap +2) | τ (D panel, ≥ 2 blocks) | none (pure (K, S), re-select) | 0.03 | **B 1.0** (K unchanged by construction) | untested in this form; E18 caveat (ties measured before labels) | redesign (S1, S9): break ties **before** the label stage among the ≤ 2 K-tied best candidates, splitting E_lab = 4 + 4; final selection (K, agree, S); guards J 0.27, B 1.0; else removed |
| M16 | **Direction normalization** (mirror so signal flows left → right) | τ_x (D panel, ≥ 2 blocks) | no mirror (re-select / post-process) | 0.03 | X, B unchanged by construction (test) | mirror by declared direction: τ_x +0.24 to +0.31 vs drawings with structural direction (C P2/P6) | removed |
| M17 | **Zero-LLM satellite + band rule** (`decorate`, §2.3) on every zero-LLM generator and the reserve | B (circuits with a block of ≤ 2 non-capacitor devices or a bias/reference block) | `decorate` off in every generator (3 blocks) | 1.0 | J 0.27, J′ 0.27, τ 0.03 | E20: satellite merge bends −2.8 [−5.1, −0.5], routing time halved (AG L, on LLM stages); band rule untested | redesign: satellites only (no band rule); else removed (then the LLM's `attach_to` and bands are ignored too, keeping field domains equal) |

### 3.2 LLM components (ANCHOR-v3 only; ablated on ANCHOR)

**Order of decisions (MF9).** On C, after the backbone rows: (1) L3 on MP (it needs its own run); (2) L2 and L4 by
re-selection; (3) the frozen ANCHOR configuration is assembled from these decisions; (4) the credit routes of §5.3 are
computed **on that final configuration**. The configuration that earns credit is the one that is frozen.

| ID | Component and mechanism | Primary outcome (scope) | Ablation (cost class) | m_k | Guards | Probe status | If it fails |
|---|---|---|---|---|---|---|---|
| L1 | **LLM arrangement proposals**: 3 slots (primary + 2 alternatives); stage-union blocks; `attach_to` satellites, bands, mirrors | J (G panel, ≥ 3 stages) = **H-LLM-J** | slots filled by the twin mix with the matched pair edit (= the Z-twin), and every family member (§5.2) | credit rule §5.3 (= §4.5 in full) | V 1 pp, B 1.0, J′ 0.27, runtime (R_eff) +20% | E9: −0.79 [−1.81, +0.00] vs a random second candidate (n = 25, 1 seed); E10: B +4.6 for one arrangement | the pre-chosen D-M3 option (§6.5) |
| L2 | **LLM signal direction** (`signal_in` / `signal_out`) into M16 and `agree` | τ_x (D panel, ≥ 2 blocks) | Z-src direction (re-select) | 0.03 | — (X, B invariant) | untested against Z-src | field ignored; Z-src direction |
| L3 | **LLM soft-pair verdicts** (drop or add W_SYM on soft candidates of the 3 LLM slots) | MP F1 (MP panel) | `llm_pairs=off` (3 blocks) | 0.05 | **J 0.27, B 1.0** (equalized, S5) | the LLM's added pairs hurt (E4); verdict-only effect unmeasured | field ignored. **MP panel on C < 15 circuits → ignored by default (MF13)** |
| L4 | **LLM semantic order in the tie-break** | τ (D panel, ≥ 2 blocks) | Z-src order in ANCHOR's tie-break (re-select) | 0.03 | B 1.0 | untested | Z-src order |

Ignored fields remain in the frozen prompt, so that the frozen prompt is exactly the one tested. The method does not
read them, and the paper says so.

### 3.3 Removed now (development evidence; U3)

| Removed | Evidence | Replacement |
|---|---|---|
| LLM label prior (`label_nets`) as the label decision | E2 | zero-LLM label stage (M12) |
| LLM-added symmetry pairs; LLM rows/cols/relations/rails/axis devices as soft CP-SAT terms | E3, E4 | arrangement proposals consumed by composition (L1); soft-only, matched pair verdicts (L3) |
| LLM verdicts on hard pairs | E15 (every symmetry removal lowers X, so a free veto wins J by construction) | hard pairs fixed in both arms |
| Published selection score (0.3·n_labels, `10·(1 − conv)`) for the method | E1, P1b; the convention term is circular | (K, S) objective (M13). The published score stays for legacy rows only |
| Additive selection S = X + Lw + 0.2·B | E19 (bends discount labels; 21% of S-lowering label edits raise J) | lexicographic (K, S) |
| HPWL gate-side local search (`_optimize_flips`) | identical drawings on 28/30 AG and 54/54 LTspice; the crossing-proxy variant is worse, X +1.29 [+0.35, +2.41] | gate-side heuristic (M5) |
| Islands | ±0.04 (T8); rule L1 | — |
| Global hard symmetry (round-2 form) | E15 | block-local symmetry (M7) |
| I6 role order as the block order | E6 (no better than random) | Z-src order (ZS) |
| Round-2 whole-intent critic; A's LLM repair call | critic +0.77 X, 22% accepted; repair untested; extra cost and latency | zero-LLM move search (M10) |
| Device-level LLM partitions; I6-style merge/snap of LLM stages | B +8 to +12 at L (device-level); merge/snap destroys τ (0.63 → 0.29–0.30) | stage-union blocks + `attach_to` |
| B's guard (accepts the LLM candidate at up to max(1, 10%) more crossings) | trades the headline for τ | symmetric integer-K tie-break (M15) |
| Wrapped 2-D floorplan; FC-o as main composition | slower routing, +area, +X (B) | band composition |
| Bridge labels (C) | untested; build cost | possible redesign of M12 only after one failure, not planned |
| Per-block routing inside the method | X +2.3 [+0.9, +3.8], no acceptance row (MF15) | separate descriptive mode `anchor_v3_fast` (§2.8) |
| LLM function words as container titles | an LLM output channel with no measured effect (MF15) | I6 role words in both arms |
| Caption/description as an input | not a component under C-raw | C-desc stays a secondary condition |

### 3.4 Output features (justified by the contract, not by U3 effect)

Containers (Q), xschem export, legends, the directives box and `reverify` change *what is delivered*, not the drawing
the search selects. They carry no readability claim (U2). They are kept iff:
- `quotient_ok` is 100% on the emitted files;
- dropping them does not improve J by > 0.27 or B by > 1.0 (one-sided 95%, C's G panel, 1 block).

Otherwise containers are switched off and hierarchy stays metadata (plan cut-list item 4).

---------------------------------------------------------------------------------------------------------------------

## 4. Metrics (primary outcomes fixed before the freeze)

### 4.1 Primary outcomes

| Code | Outcome | Definition | Gold / source | Never in the objective? |
|---|---|---|---|---|
| X | crossings | proper crossings between wires of different nets on the read-back drawing, junction dots excluded (`crossings_diffnet`) | geometry | in K (the optimizer); held-out check §4.3 |
| **J** | **X + Lw (headline)** | X plus wire-replacing label symbols; a symbol counts exactly as one crossing | geometry | in K |
| B | bends | geometric bends (`metrics._geometric_bends`) | geometry | in S only (orders equal K) |
| τ | designer agreement | Kendall τ-b of device x- and y-order against the designer drawing, mean of axes; **τ_x and τ_y reported separately in every row**; own-slot chance exactly 0 (I8 `order_agreement`, devices mapped through rename maps under C-raw) | NSX-dev-C (decisions); LTspice core and P0-T (tuning); NSX-v1 (confirm) | **never seen by the method** |
| MP | mirrored-pair F1 | pairs drawn mirror-symmetric from pin geometry (I8 `mirror_pairs_from_pins`) against gold pairs | ALIGN-public `.const.json` symmetry pairs; designer-mirrored pairs in LTspice, P0 and NSX-dev-B drawings; NSX-v1 | never seen |
| V | verified rate | contract §2.4 `verified` on the emitted file; ITT (undecided, timeout or reject = not verified) | contract | gate |
| V_ind | independent verified rate | netgen L1 match of `write_spice(extract(drawing))` against the source netlist (amendment 4) | netgen 1.5.272 (installed, self-tested 8/8) | never seen |
| R | runtime | placement det-s (sum and max leaf), routed evaluations, LLM calls and latency, R_eff, wall per stage in a quiet window, `t_first_verified` | — | — |

**Guard outcome:** J′ = J + G_nr (S7), margin 0.27, for M6, M12, M17 and both credit routes; reported everywhere.

**Secondary:** area per device, wirelength, Lw alone, V_s, `lookups_io`, `fb_broken`, `quotient_ok`, rung, plan
validity, refill counts per arm, bonus utilization, identical-drawing counts.

**Removed from all outcome tables:** `convention_score` (plan §2.5 #16; an appendix only, next to the human value).

### 4.2 Panels (each row of §3 names its panel)

| Panel | Decision part (in C) | Tuning part (in T) | Used for |
|---|---|---|---|
| G (geometry) | AG-fresh-C S–L (90) under C-raw; NSX-dev-C flat ≤ 45 devices with verified ingest | AG-dev S–L; ALIGN ≤ 45; LTspice; P0-T | J, X, B, J′, V, V_ind, R |
| D (designer) | NSX-dev-C cells with an accepted reference (§4.4) | LTspice core 46; P0-T cells with an accepted reference | τ, τ_x, τ_y |
| MP | NSX-dev-C cells with ≥ 1 designer-mirrored pair; ALIGN-C with `.const.json` pairs; LTspice-C with ≥ 1 designer-mirrored pair (MP-only exception, §4.4) | ALIGN-T, LTspice-T, P0-T with gold pairs | MP F1 |
| descriptive | — | AG-dev XL 17, ALIGN > 45 devices and VCOs, the 45→160 scale curve, AG `anon_raw` | no decisions |

### 4.3 Guards against selecting on the outcome

- **Held-out-term check.** Every search component (M8, M10, M12) also reports X when the X term is removed from K
  (re-selection from the same pool).
- **Outcomes the method never sees.** τ, MP and V_ind are computed only from artefacts the method never reads.
- **Identical-drawing counts and the noise band.** Each row reports the identical-rerun rate and the p95 |ΔJ| of two
  identical runs of the full configuration at seed block 0.

### 4.4 Development data and splits (pre-registered now; never re-drawn)

**Why the split changed (MF5, E21).** The round-3 probes touched 106 AG ids (all 90 AG-dev S–L), 33/33 ALIGN and
52/54 LTspice circuits. E1–E24, K_max, E_move, E_lab, λ, the bends cap and the move language were set on them, so they
cannot decide anything. No probe ever computed MP, and no probe touched the NSX-dev pool.

**Sets.**

| Set | Content | Role |
|---|---|---|
| **T** | AG-dev S–L 90 (+ XL 17, descriptive); ALIGN 33 (+ 4 VCOs, descriptive); LTspice 54; AG `anon_raw` 45; **P0-T** = P0 cells with `int(sha256("m3-split|" + id)[:8], 16) % 3 == 0` | tuning: prompt versions, role choice, twin mix, Z\*_τ, ΔE/ΔK, the M3 switch, W_SYM if needed, the PDK-name check (S10) |
| **AG-fresh** | `stratified(P, 40, seed=2)` over tiers S–L, where P = `analoggenie()` minus the ag_main and ag_test ids, minus every circuit whose WL hash equals one of theirs (the anon sets are renamed copies and are covered), with within-pool WL duplicates collapsed to the lowest id. 120 circuits | — |
| **AG-fresh-H** | the 10 circuits per tier of AG-fresh with the lowest sha256("m3-holdout|" + id). 30 circuits | **sealed**: run only under option E3 (§6.5) |
| **C** | **AG-fresh-C** (the other 90: 30 S, 30 M, 30 L); **NSX-dev-C** = P0-C (the other two thirds of P0) ∪ NSX-dev-B (every cell, after the G1 draw) | every component decision and the LLM credit decision |

- **Dry run (feasibility, 10-15).** After the exclusions the pool holds S 563, M 1,186, L 939 circuits; the dry run
  drew 120 ids (`r3/m3v3rev/ag_fresh_dryrun.json`, sha256 `34934b42…ca86f`, simple WL). WP-K re-derives the list on
  10-15 with the production WL hash (`canon.py`); any difference is logged and the production list wins.
- **MP-only exception.** ALIGN and LTspice circuits whose `m3-split` hash is not 0 form the decision part of the MP
  panel only. They never decide a J or τ question. W_SYM may be tuned only on T's MP part.
- **Reference acceptance (MF12; pre-registered; replaces the two raters removed by U2).** A designer drawing is an
  accepted reference iff:
  1. two-way `xschem_read` validation: the reader's extracted netlist equals xschem's own netlist on topology, device
     class and W, L, nf, m/mult;
  2. pin-coordinate match: every device pin's coordinate, as read, lies on a wire end, junction or label of the net
     that xschem's netlister assigns to that pin;
  3. `wired_pin_share` ≥ 0.5.
  The same rule replaces the rater screen for NSX-v1 (§7.4). LTspice drawings use `read_asc` with the analogous
  checks.
- **NSX-dev-C readiness.** A cell joins C's panels iff its ingest is verified on the engine that runs C (the probe
  engine through WP-I's PDK-to-primitive converter, §6.1) and, for D and MP, its reference is accepted, all by
  **10-22 18:00**. The composition of C is frozen then and logged with its hash.
- **Minimum sizes (pre-declared).**
  - The τ route and the τ components are decidable on C iff the D panel's ≥ 2-block scope holds ≥ 20 circuits.
    Otherwise they are "not decidable on development data": there is no τ credit, and the τ components revert to
    their simpler level (M3 local rows, M15 removed, M16 removed, L2 and L4 ignored). Their T results are reported
    as exploratory only.
  - MP decisions need ≥ 15 gold-pair circuits in C's MP panel. Otherwise "insufficient data": M7 becomes soft for all
    pairs (W_SYM from T), L3 is ignored, M1 is a correctness item without an effect claim (MF13). T ∪ C pooling is
    never used.
- **Expected sizes.** T ≈ 230 circuits (AG-dev 90, ALIGN 33, LTspice 54, P0-T ≈ 32, `anon_raw` 45 for checks).
  C ≈ 90 AG-fresh-C + ≈ 64 P0-C + ≈ 35–45 NSX-dev-B flat cells; the C G panel holds ≈ 95 M/L circuits. P0 is mostly
  sg13g2 and S tier (65 of 105 cells), so the D panel is the binding constraint.
- WP-K writes `data/dev_splits_r3.json` (T, AG-fresh, AG-fresh-H, C, MP exception) on 10-15, NSX-dev-B membership
  after G1, and the frozen C composition on 10-22; each SHA-256 goes into the decision log.

### 4.5 Statistics and the acceptance rule (U3, operational)

**Unit and pooling.**
- The unit is the circuit; NSX-dev cells are clustered by project.
- Per circuit, the outcome is the mean over the row's seed blocks: three blocks {0, 1000, 2000} for 3-block rows and
  every credit contrast; block 0 for 1-block rows, compared with the full configuration's block 0.
- The LLM sample id is 0 on development data.

**Estimands.** Paired means: Δ_k = O(drop-k) − O(full), oriented so that positive means "removing k is worse". CIs are
percentile bootstrap with 10,000 resamples by circuit or cluster.

**Keep component k iff all four hold on C (its panel and scope):**
1. **Activity.** Drop-k changes the selected drawing (placement hash, label set or geometry hash) on ≥ 20% of in-scope
   circuits.
2. **Effect.** The one-sided 95% lower bound of Δ_k is > 0 **and** mean Δ_k ≥ m_k.
3. **No harm.** For every guard outcome j, the one-sided 95% upper bound of the improvement that drop-k brings on j is
   < margin_j.
4. **Robust.** If the scope has fewer than 40 circuits, condition 2 holds under every leave-one-circuit-out resample.
   Otherwise the result is "fragile" and counts as a failure (E17).

**The same four conditions decide both LLM credit routes (§5.3), with the LLM's removal as "drop-k".**

**Minimum effects m_k and guard margins** (no component-specific exceptions, S5).

| Outcome | m_k | Guard margin |
|---|---|---|
| J, X, J′ | 0.27 per circuit (δ_X from I3's seed blocks) | 0.27 |
| B | 1.0 | 1.0 |
| τ, τ_x, τ_y | 0.03 | 0.03 |
| MP | 0.05 | 0.05 |
| V, V_ind | 2 pp | 1 pp |
| runtime (R_eff) | 20% | +20% |
| area | — | +40% (M2, M3 only) |

**Decision.**
- Pass → keep.
- Fail → the pre-declared redesign in the "If it fails" column, re-tested once on C by 10-27.
- Still failing → removed, or reverted to the stated simpler level.
- "Unchanged" (inactive, or an interval containing 0) counts as a failure.

**Multiplicity.**
- Component decisions use one pre-declared outcome each, at one-sided α = 0.05. The T/C split and the single re-test
  are the forking-path control.
- The two LLM credit routes are Holm-adjusted (§5.3).

**Reporting.** Every row prints the activity rate, n in scope, mean, CI, better/worse/zero counts, the noise band and
the leave-one-out maximum shift. Losing arms are reported.

---------------------------------------------------------------------------------------------------------------------

## 5. Zero-LLM control family, matched budgets and LLM credit

### 5.1 Matched-budget accounting (applies to every row)

| Matched quantity | How it is matched |
|---|---|
| Label space | `eligible(c, roles, z)` for every arm, built zero-LLM. The method space is the same for ANCHOR, the twin and every control |
| Arrangement field domains | every field the LLM can set (partition as stage unions within K_max, order, bands, mirrors, satellites) is producible by some zero-LLM generator (`part`, `rand`, `beam`, `prox`, `decorate`); enforced by a test |
| Placement model | one CP-SAT family and leaf budget rule; the same `LeafCache`; leaf-set slots counted (8) and det-s logged |
| Routed evaluations | E = 28 for every arm. The twin adds ΔE (or ΔK, §2.7), net of its proxy CPU time |
| Refills | one shared reserve stream for duplicates and short plans in both arms; counts logged per arm |
| Pairs | hard pairs identical in both arms; soft-pair edits matched in count per circuit in credit runs (§2.5) |
| Selection | (K, S), the gate and the ladder are identical. The tie-break is symmetric: each arm uses its own semantic order (LLM vs Z-src) |
| Direction | each arm uses its own direction source (LLM vs Z-src) |
| Container titles | I6 role words in both arms |
| Seeds | three placement seed blocks; common placements wherever the arrangement is shared (ZS is shared by construction) |

### 5.2 The control family

| Row | Definition | Why it is strong | Cost class on C |
|---|---|---|---|
| **Z-twin** (headline) | ANCHOR-v3 code with arm = twin: ZS + 3 slots from `cfg.twin_mix`, Z-src tie-break and direction, matched pair edit (credit runs), + ΔE (or ΔK) | identical search; only the LLM's information is removed; latency converted | 3 blocks |
| Z-twin-E | the same without the latency bonus | equal-evaluation reading (ROUND3_DECISIONS §2 wording) | prefix of the Z-twin (12-move snapshot + its own 8 label evaluations); a separate run if ΔK is the headline conversion |
| C_struct8 | block-wise ZS × 8 seeds, same moves and labels (= M8's ablation) | no arrangement search | 3 blocks |
| C_rand | ZS + 3 random orders × 2 seeds | E6: best-of-4 random −1.87 | screen |
| C_beam | ZS + first-improvement beam over block swaps, band moves, mirrors and satellites at the same slot budget | adaptive arrangement search | screen |
| C_part | ZS + 3 zero-LLM alternative partitions × 2 seeds | separates "a different partition" from semantics | screen |
| **C_proxy** | ZS + 3 `prox` arrangements × 2 seeds (MF3) | the zero-LLM analogue of an LLM ranking arrangements without routing; also the congestion rule of ROUND3_DECISIONS §2 | screen |
| **C_level** | ZS + {ZLO, ZLM, ZL} × 2 seeds (MF4) | level order realized in x; the τ comparator candidate | screen, or 3 blocks if it is Z\*_τ |
| C_flat8 | flat CP-SAT with I6 structures, 8 seeds, same moves, labels and objective (= M2's ablation) | Rules-BoN generalized to the v3 pipeline | 1 block (M2 rule) |
| Label-stage controls | inside the twin: greedy vs C\* (I3 Family P, fixed 10-30), `cong`, `greedy_all_cap_J`, `beam3_J`, `LS_J` at E_lab | strongest label searches (amendment 3) | post-freeze (plan L2) |
| Legacy and external | Rules-BoN, Rules-BoN+L, ANCHOR-r2 (`agent_labels` replay, labelled "title present / captioned"), ELK K1/K4, Weave (polarity-safe for readability) | continuity; plan §4.3 | post-freeze |

**Screens and promotion (MF11).** Screen rows (C_rand, C_beam, C_part, C_proxy, C_level unless it is Z\*_τ, and
C_flat8) run on seed block 0 only. The screened member with the lowest block-0
mean J on C's G panel (≥ 3 stages) is promoted to three seed blocks if its block-0 mean J is within 0.27 of the
Z-twin's block-0 mean J or below it; at most two members are promoted (the second by the same rule). Promotion is
mechanical and logged before any credit contrast is computed.

**Strongest controls (one comparator per route, S4).**
- **Z\*_J (J route):** the member of {Z-twin, Z-twin-E, C_struct8, promoted members} with the lowest three-block mean
  J on **C's G panel, ≥ 3 stages**, the route's own panel, scope and outcome. Choosing it on the decision data itself is
  conservative for the LLM.
- **Z\*_τ (τ route):** fixed on **10-23 on T**, before C is touched: among {Z-twin, Z-twin-E, C_struct8, C_rand, C_beam,
  C_part, C_proxy, C_level}, the members whose J is non-inferior to ANCHOR's on T's G panel (one-sided 95% upper bound
  of J(member) − J(ANCHOR) < 0.27), and of those the one with the highest mean τ on T's D panel (≥ 2 blocks). If none
  is non-inferior, the member with the lowest mean J on T. It runs on C at three seed blocks. Every family member's τ on
  C is reported next to it.
- **Confirmatory:** Z\*_J is re-chosen by the same rule on the post-freeze AG-dev S–L run (three seed blocks) and fixed
  10-30 together with C\*; Z\*_τ keeps its development identity. Both identities are appended to the NSX
  pre-registration before the unseal.
- Ladder roles use the same two comparators: R-A J route → Z\*_J; R-A τ route → Z\*_τ; R-B (J) → Z\*_J (which competes
  with C_proxy); R-C (τ) → Z\*_τ.

### 5.3 LLM credit (pre-declared; decision on C, after §3.2's L-decisions; confirmation on NSX-v1)

Both routes are computed on the **final ANCHOR configuration** (L2–L4 already decided), and the twin uses the matched
pair edit whenever L3 is kept.

- **H-LLM-J (J route).** Drop-k = "replace ANCHOR-v3 by Z\*_J". Credit iff §4.5 holds in full on C's G panel, ≥ 3
  stages:
  - activity: ANCHOR's selected drawing differs from Z\*_J's on ≥ 20% of in-scope circuits;
  - effect: one-sided 95% lower bound of J(Z\*_J) − J(ANCHOR) > 0 **and** mean ≥ 0.27;
  - no harm: B 1.0, J′ 0.27, V 1 pp, V_ind 1 pp, runtime (R_eff) +20%;
  - robust: leave-one-out if n < 40.
  - Z-twin-E and every family member are reported alongside.
- **H-LLM-τ (τ route).** Drop-k = "replace ANCHOR-v3 by Z\*_τ". Only if the D panel is decidable (§4.4). Credit iff
  §4.5 holds in full on C's D panel, ≥ 2 blocks:
  - activity ≥ 20%; effect: lower bound of τ(ANCHOR) − τ(Z\*_τ) > 0 **and** mean ≥ 0.03;
  - no harm: J non-inferior at 0.27 (one-sided 95% upper bound of J(ANCHOR) − J(Z\*_τ) < 0.27) on **both** C's D and G
    panels; B 1.0; V 1 pp; runtime +20%;
  - robust: leave-one-out if n < 40;
  - **contamination check (S3):** the sign of Δτ is the same under C-anon on C's D panel (NSX-dev-C rerun under C-anon).
  - τ_x and τ_y are reported separately; the route is decided on τ (mean of axes) only.
- **Holm** over the two routes, one-sided α = 0.05: the smaller p-value must be < 0.025 and the other < 0.05 to claim
  both.
- **C-anon activity check** (AG-fresh-C under C-anon is not run; AG `anon_raw` is used as before). ANCHOR's selected
  arrangement must differ from Z\*_J's on ≥ 25% of cells. Otherwise the paper states that the LLM channel is inactive
  without names (I8 H3 rule). This check does not block the credit decision.
- **Diagnostics (MF14; reported, never decisions)**, arrangement stage only (2 seeds, no moves or labels), seed block
  0, C's G panel: (D1) the LLM's partition with Z-src order; (D2) a zero-LLM agglomerative merge of the ZS stages to
  the LLM's own block count *for that circuit*, Z-src order; together with ZS and the LLM primary. They separate
  "semantics" from "coarser granularity", since stage unions never have more blocks than ZS.
- **The paper's LLM claim** is exactly the route that passed on C, confirmed or not on NSX-v1 as it comes out (§7.4).

---------------------------------------------------------------------------------------------------------------------

## 6. Development iteration protocol (2026-10-15 → 10-28 freeze)

### 6.1 Integrity rules and the engine

- Only T, C and AG `anon_raw` are used. AG-fresh-H, AG-test, NSX-v1 and every NSX C-desc cell are not run before the
  freeze (AG-fresh-H only under option E3).
- **Recorded deviations:** B's probes viewed 10 AG-test L rows, then discarded them; the round-3 probes exposed the
  old decision set (E21), which is why C was redrawn. Both are logged in the decision record.
- LLM calls on C happen **only** with the final prompt of the chosen role, after the choice on T.
- At most 3 generator prompt versions (v3.0–v3.2) and at most 2 ranker versions. Every version's T results are logged
  with the reason for the change.
- K, the seeds, the budgets, λ = 1, the bends cap 2, m_k, the margins, W_LVL, N_prox and the split rules are fixed now
  and never tuned. W_SYM may be set once, on T, only if M7 fails or the MP data are insufficient.
- Every decision rule is written into `refine-logs/round3/M3_dev_log.md` **before** its run, with the date. The
  component decision table goes into `refine-logs/round3/M3_component_decisions.md` before the NSX unseal.
- **Engine (MF10; committed now).** All C decisions run on the **probe engine** `r3/m3/`: the round-2 engine, the I6
  prototype, and the A/C/judge probe code behind the §2 interfaces, with `N2S_ABL=noislands`.
  - **Ports by 10-17:** `canonical_order`, rule L1, the I6 lemma with slack domains, the gate-side heuristic and
    flow-level rows are ported into the probe engine, each with its unit test.
  - **Gate:** the production `binding.verify_file` if the verifier API froze on 10-22 and R-2 passed by 10-23 12:00;
    otherwise the round-2 `exact_nobulk` gate, with V_ind (netgen L1) as the independent check.
  - **NSX-dev cells** enter the probe engine through WP-I's PDK-to-primitive converter (`pdk.py` map → primitive `M`
    lines), not the r3 parser. If it is not green on ≥ 80% of NSX-dev-C cells by 10-22, NSX-dev-C leaves the C matrix
    (the τ route then becomes undecidable, §4.4).
- **Decision transfer (replaces byte identity).** The production r3 engine, in deliverable mode, re-runs 40
  pre-declared C circuits (the G-panel M/L circuits with the lowest sha256("m3-transfer|" + id), fixed 10-15) at seed
  block 0 for the full configuration, Z\*_J, Z\*_τ and every kept component's ablation. A decision transfers iff the
  production mean Δ has the same sign as the probe engine's on the same circuits and block and, for "keep" decisions,
  is ≥ m_k/2. An untransferred component reverts to its simpler level; an untransferred credit route is treated as not
  passed.
- **Prompt-hash gate.** Every T ∪ C prompt renders byte-identically under the production engine. A mismatch is a
  freeze blocker fixed in the production stage code (the I6 prototype is the oracle), never by re-calling.
- **Terminal rule.** If the decision transfer or the prompt-hash gate is not green by 10-28 12:00, the freeze moves to
  **10-29 12:00**; whatever is still untransferred then reverts to its simpler level, the method freezes with that
  configuration, and the unseal stays 10-30. There is no further slip.
- The server environment is pinned (R-5). Effort is measured in det-s, evaluation counts and R_eff. Wall time counts
  only inside the quiet window.

### 6.2 Day by day

| Date | Runs (data) | Output | Decision rule applied that day |
|---|---|---|---|
| **10-15 Thu** | Lead adopts this file. WP-K writes `dev_splits_r3.json` (T, AG-fresh, H, C, MP exception, transfer set). Probe engine assembly continues (`zsrc`, generators incl. `prox`/`zlo`/`zlm`, `decorate`, reserve, `LeafCache`, `compose`, moves, greedy, (K, S), tie-break, `normalize`) | split hashes | — |
| 10-16 Fri | **Iteration 0, zero-LLM, T, seed block 0**: Z-twin per twin-mix candidate; C_level, C_proxy; backbone rows at single-candidate level; tie frequency in the v3 pool shape (S1); bonus utilization (S8). **D-M1…D-M6 and the D-M3 choice due** | `m3_iter0.out` | none (T is tuning) |
| **10-17 Sat** | Ports done. **Probe-engine go/no-go** (§6.6 F5). `PLAN_V3` v3.0 rendered; validator tests on cached intents (plumbing only). v3.0 calls on T-core (≈ 110 M/L circuits, ≈ $2.8). G1 beacon → NSX-dev-B membership | go/no-go note; validity and repair counts | v3.0 usable iff ≥ 90% `ok`/`partial`, 0 new pairs and 0 hard-pair verdicts pass validation |
| 10-18 Sun → 10-19 Mon | **Iteration 1 on T** (block 0): ANCHOR-v3 (v3.0) vs Z-twin(mix) vs family; L1–L4 pre-reads; failure classes (granularity, order, bands, satellites, short plans) | `m3_iter1.out` | — |
| 10-20 Tue | v3.1 on T-core. ALIGN-public `.const.json` mirrored (WP-I). LTspice τ route under C-anon (S3 pre-read, ≈ $1.2) | `m3_iter2a.out` | **Early-warning rule:** if v3.0 and v3.1 both show the wrong sign on T for both routes, the lead informs the user the same day and starts R-B and R-C on T at probe level |
| 10-21 Wed | R-B ranker v1 on T (if triggered); R-C from the v3.x fields. M3 switch and W_SYM (only if needed) on T. ΔE vs ΔK on T with the utilization rule. PDK-name check on P0-T (S10) | `m3_iter2b.out` | M3 switch = lowest mean J on T among {25, 35, ∞}; conversion per §2.7 |
| 10-22 Thu | v3.2 (last generator version) or R-B v2 on T. NSX-dev-C ingest and reference acceptance; **C composition frozen 18:00** | `m3_iter3.out`; C hash | — |
| **10-23 Fri** | **Role and prompt choice on T** (§6.4); twin mix; **Z\*_τ fixed on T**. Final-prompt calls on C (≈ 200, ≈ $5.0), remaining T (≈ 120, ≈ $3.0), NSX-dev-C D panel under C-anon (≈ 60, ≈ $1.5) and AG `anon_raw` (45, ≈ $1.1). Prompt-hash manifest of T ∪ C recorded. **C matrix starts in the evening** on the probe engine (D-M2 from 10-23) | written choices in `M3_dev_log.md` before any C result is read | role = smallest one-sided p for its own route on T (ties → R-A); final version = lowest mean J on T's G panel (ties → τ on T's D panel); twin mix = lowest mean J on T |
| 10-24 Sat | C matrix running (§6.2 compute). Production integrated dry run (plan amendment 6) in parallel | — | — |
| 10-25 Sun | Screens finish → promotion; 3-block rows finish. `analyze_components.py` in the fixed order: backbone rows → L3 → L2/L4 → final configuration → credit routes | draft decision table | §4.5 per component; §5.3 credit |
| **10-26 Mon** | **G-B gate**: decisions written. Failed components start their single redesign re-test on C. **If no credit route passed, the pre-chosen D-M3 option is executed** | `M3_component_decisions.md` v1 | §4.5; §6.5 |
| 10-27 Tue | Re-tests complete; components failing twice are removed. Render freeze (plan); integrated green. **Decision-transfer re-run and prompt-hash gate** on the production engine (WP-P 10-26, WP-G 10-27, plan windows) | decision table v2; transfer report | §6.1 transfer rule |
| **10-28 Wed** | **`v3-method-freeze`** (or 10-29 12:00 under the terminal rule): prompt text + SHA-256, role, twin mix, Z\*_τ, budgets and the conversion, (K, S), tie-break, split hashes, final component list | pre-registration addendum (§7.4) | after this, any change is a labelled re-run |

**Compute for the protocol (MF11; re-estimated from E23: 6.2 s mean per routed evaluation at M/L under load, flat
placement ≈ 70 s; C's G panel ≈ 95 M/L circuits; S-tier cost negligible).**

| Block | Rows | Worker-hours |
|---|---|---|
| C, three seed blocks | ANCHOR; Z-twin (+ prefix/extension rows: Z-twin-E, M10's pre-move label run, M12's reassigned extension); C_struct8 (= M8); M3; M7; M9; M10 reassigned; M17; L3 (only if the MP panel suffices); Z\*_τ if not among these. ≈ 300 evaluations per circuit-block | ≈ 150 |
| C, one seed block | C_flat8 (= M2, flat placements, ≈ 19 h); M1 (conflict scope); M4a; M4b; M5; M6; M11; M14 (≈ 28 h); screens C_rand, C_beam, C_part, C_proxy, C_level (≈ 23 h); diagnostics D1/D2 | ≈ 75 |
| C, promotions and re-tests | ≤ 2 promoted members × 2 more blocks; one re-test per failed component | ≈ 40 |
| T iterations | iterations 0–3 at one seed block | ≈ 35 |
| Decision transfer | 40 circuits × ≈ 12 rows × block 0, deliverable mode | ≈ 25 |
| **Total** | | **≈ 325** (the earlier ≈ 115 was about 3× too low) |

- With 16 workers the C matrix (≈ 265 h) takes ≈ 17 h wall; with 8 workers ≈ 33 h. Both fit 10-23 evening → 10-25.
- **D-M2 becomes:** 16 workers 10-23 → 10-27 (in addition to the plan's 10-28 → 11-05 reservation).
- **Prune order if compute falls short** (pre-declared, applied mechanically): (1) S-tier circuits leave the 1-block
  rows; (2) screens run on AG-fresh-C only; (3) M3 and M17 drop to two seed blocks; (4) NSX-dev-C stays only in the D
  and MP panels.
- Footprint under `r3/m3/`: ≤ 2 GB, with candidate drawings kept only for the selected drawing and the ablation arms.
  Cleaned to ≤ 200 MB after the freeze.

### 6.3 What happens on each outcome (pre-declared)

| C outcome | Consequence |
|---|---|
| H-LLM-J passes (and transfers) | L1 kept with the L2–L4 decisions already made. Paper branch L-J (§9) |
| Only H-LLM-τ passes (and transfers) | L1 kept as the proposal source (it carries the order). Paper branch L-τ |
| τ route not decidable (D panel < 20) and the J route fails | as "neither passes" |
| Neither passes for the chosen role | No second role is tried on C (that would be testing several times on the same data). The pre-chosen D-M3 option (§6.5) |
| A backbone component fails twice, or does not transfer | removed or reverted (§3.1). The twin changes identically, because it shares the code |
| Z\*_J or Z\*_τ is a family member other than the Z-twin | the credit test uses it (conservative). Its identity is logged |

### 6.4 LLM fallback ladder (choice made on T only; only one role goes to C)

| Role | What the LLM does | Credit route | Matched control | Extra calls |
|---|---|---|---|---|
| **R-A (primary)** | generator: semantic plan → 3 arrangement slots + direction + soft-pair verdicts (§2.5) | J or τ | Z\*_J or Z\*_τ | 3 versions × T-core |
| **R-B** (probe level unless chosen on 10-23) | ranker: the zero-LLM generators produce 12 arrangements (ZS, ZL, ZLO, 3 rand, 3 beam neighbours of ZS, 2 part); the LLM sees compact summaries (blocks as stage lists with I6 role words, order, bands) and picks 3 to route | J | Z\*_J, which includes C_proxy (the zero-LLM ranker) | ≤ 2 versions × T-core (geometry part) |
| **R-C** (probe level) | semantic seeding: LLM `port_roles` / `signal_in` / `signal_out` replace the structural seed rule of Z-src; ZS, ZL, ZLO and ZLM are recomputed from LLM seeds | τ (J non-inferior) | Z\*_τ | none (reuses the v3.x fields) |

The choice rule is fixed now: the role with the smallest one-sided p-value for its own route on T, with ties going to
R-A. A τ-route role is eligible only if the LTspice C-anon pre-read (10-20) has the same sign. After the choice, C is
touched once.

### 6.5 If the LLM does not win on development data (D-M3, decided by the user by 10-16)

The user picks **now** which option applies if no credit route passes on C (or none transfers). On 10-26 the lead
executes it and sends the user the C table (every route, every family member, every L-row, the T history) for
information. Nothing is decided silently or under deadline pressure.

| Option | What freezes | Consequence |
|---|---|---|
| **E1 (architect's recommendation)** | ANCHOR-v3 without the LLM role: the method *is* the Z\*-search (standalone twin, no pair edits). The chosen LLM role is frozen as a pre-registered NSX arm with its development result | U3's "every component has an effect" holds; U3's "the LLM stays in the method" does not. The paper reports a measured null LLM result against a strong control |
| E2 | ANCHOR-v3 keeps the LLM role, stated as having no measured effect on development data | violates U3's "remove components without effect"; the paper may make no LLM benefit claim |
| E3 | Extend development by ≤ 3 days, until 10-31: one further LLM role designed from the C failure analysis and tested on **AG-fresh-H** (30 sealed circuits, J route only; ≈ $0.8), never on C again | the freeze moves to 10-31 and the unseal to 11-02; the I/O freeze and the 11-03 label analysis slip by 2 days; the abstract date 11-11 holds with less buffer. With n = 30 its power is low; the τ route cannot be tested |

Neither confirmatory set is touched under any option.

### 6.6 Feasibility conditions (all five are gates; the 10-28 freeze holds only if they hold)

| # | Condition | Owner | Date | If it fails |
|---|---|---|---|---|
| F1 | C runs on the probe engine (committed in §6.1) | lead | now | — |
| F2 | The C matrix is pruned as in §3 (cost classes, screens, prefix rows, 1-block strong-prior rows) | WP-K | 10-15 | prune order §6.2 |
| F3 | D-M1 … D-M6 approved, and the D-M3 option chosen, by 10-16 | user | 10-16 | D-M1 late: calls start late and v3.2 is dropped first; D-M2 late: the prune order applies; D-M6 late: C is NSX-dev-C only (J route on fewer circuits); D-M3 unanswered: the lead escalates on 10-26 with the table and needs the answer by 10-27 12:00 (rev-1 rule) |
| F4 | R-B and R-C stay at probe level unless chosen on 10-23 | WP-J | — | — |
| F5 | **Probe-engine go/no-go, 10-17:** `anchor_v3_twin` runs end to end on the 12 smoke circuits + 20 T circuits with ≥ 95% verified; byte-identical across two runs; ZS/ZL equal judge 2's `J1_lvl.py` on the 3 fixtures; the five ports present with tests; M-tier effort ≤ 400 s per row-block | method agent | 10-17 | one 48-hour fix window to 10-19 12:00; then the pre-chosen D-M3 option applies early |

---------------------------------------------------------------------------------------------------------------------

## 7. Changes to the plan

### 7.1 Work packages (additions to plan §3.2; effort in agent-days; owners unchanged except the new WP-M3)

| WP | Exact change | +Effort | Due |
|---|---|---|---|
| **WP-M3** (new; method agent; `r3/m3/` probe engine) | assembles the probe engine behind the §2 interfaces, written as the production module skeletons so production WPs port rather than rewrite; ports `canonical_order`, rule L1, lemma, gate-side heuristic, flow-level rows (10-17); runs iterations 0–3 and the C matrix; go/no-go F5 | 3.0 | 10-17 (go/no-go), matrix 10-23 → 10-25 |
| **WP-H** (`hierarchy.py`, `roles.py`) | `Arrangement` (titles from I6 roles, `col_mode`), `Direction`, `PairSet`; `zsrc` (seeds, levels, ZS, ZL, **ZLO, ZLM**, direction, main path); `decorate` (satellite + band rule); `arrangements_random` with key dedup; `ReserveStream`; `arrangement_neighbours(a)` incl. satellite toggles; `alt_partitions`; **`prox_enumerate`** (candidate set; ranking in WP-P); `from_plan` (stage-union coverage, K_max split, satellites, soft-only verdicts, uncovered → Z-src rank). I6 D5: "**H is the default placer**", confirmed by M2 on C | 1.75 | port from the probe by 10-24 |
| **WP-P** (`place.py`) | `place_blockwise` with `LeafCache` keyed (circuit hash, block members, pair subset hash, seed, rows mode, col mode); `compose(leaves, a, align_rows ∈ {flow_level, local, switch(n)})` with bands, block mirror, satellites, relation devices, gap column; **compose-only scoring for `prox`** (pin MST straight-line crossings, inter-block HPWL); `col_mode='level'` soft precedence; block-local symmetry with the hard/soft split; `apply_move` (symmetry-preserving, no CP-SAT); `gate_side='heuristic'` default; `place(..., mode='flat')` for M2/C_flat8 | 1.75 | 10-26 (plan window) |
| **WP-G** (`realize.py`) | `_optimize_flips` deleted from the r3 profile; `normalize(sch, direction)`; containers from the selected `Arrangement` **with I6 role-word titles**; container acceptance per §3.4; G_nr counted for J′ | 0.5 | 10-27 (plan window) |
| **WP-J** (`agent.py`, `llm.py`, `search.py`, `labels.py`, `configs/reader_cost.json`) | `PLAN_V3` (soft candidates only, no ZS order, no title) and `RANK_V1`; `SemanticPlan`, `validate_plan`; `search.Pool` with **(K, S) lexicographic acceptance and selection**, round-robin moves with the 12-evaluation snapshot, reserve refills, matched soft-pair edit, the symmetric tie-break and bends cap; generators (`zsrc`, `zl`, `zlo`, `zlm`, `rand`, `beam`, `part`, `prox`, `llm`, `rank`); `Budget` with ΔE/ΔK net of `t_prox` and the utilization rule; methods `anchor_v3`, `anchor_v3_twin`, `anchor_v3_twinE`, `c_struct8`, `c_rand`, `c_beam`, `c_part`, `c_proxy`, `c_level`, `c_flat8`, `anchor_r2` (replay); prompt renderer ported verbatim from the probe (prompt-hash gate); score config **`xl`** = (K, S) next to `published`; candidate logs. Retired: `label_nets`, the free-pair and sketch channels of `validate_intent` (legacy replay only) | 3.25 | hooks 10-23; production port 10-26 |
| **WP-F** (`config.py`, `ablation.py`, `route.py`, `scripts/run_factorial.py`) | `EngineConfig` fields and `N2S_ABL` flags for every §3 row (`m3_flat`, `m3_localrows`, `noorder`, `norailrow`, `gate_side=none`, `bulk4`, `nosym`, `softsym`, `onearr8`, `nozsslot`, `moves_reassign`, `labels_reassign`, `rrr0`, `rung0`, `notie`, `tie_prelabel`, `nodir`, `nodecorate`, `satonly`, `llm_dir=zsrc`, `llm_pairs=off`, `llm_tie=zsrc`, `score=published`); `RouterConfig(hier=True)` stays script-level for `anchor_v3_fast` only (not merged before the freeze) | 0.75 | 10-22 |
| **WP-K** (`pipeline.py`, `metrics.py`, scripts) | result fields: `J`, `J′`, `K`, `S`, `arr_source`, `arr_key`, `n_arr`, `n_eval`, `n_leafsets`, `det_sum`, `det_max`, `R_eff`, `t_prox`, `move_acc`, `bonus_used`, `label_moves`, `tie_fired`, `dir_mirrored`, `n_refill_dup`, `n_refill_short`, `pairs_hard_hash`, `n_soft_edits`, `llm_status`, `llm_latency`, `llm_overlap_s`, `plan_repairs`, `t_first_verified`, `tau_x`, `tau_y`, `tau`, `mp_f1`, `v_ind`, `draw_hash`; `data/dev_splits_r3.json` (§4.4 incl. AG-fresh with production WL, H, transfer set); `scripts/analyze_components.py` (§4.5 for components and credit, scopes, activity, leave-one-out, noise band, screens/promotion, decision order); `scripts/transfer_check.py` (decision transfer + prompt-hash gate); `scripts/run_scale.py` (45→160 incl. `anchor_v3_fast`); nightly **R-6**: `anchor_v3_twin` byte-identical across two runs on the 12 smoke circuits | 1.75 | splits 10-15; analysis 10-23; transfer 10-27 |
| WP-I (`designer_metrics.py`, `datasets.py`, `eda/xschem_read.py`, `pdk.py`) | MP gold: ALIGN-public `.const.json` mirrored and loaded by **10-20**; designer mirrored pairs from pin geometry (LTspice, P0, NSX-dev-B); **automatic reference acceptance** (§4.4); **PDK-to-primitive converter** for the probe engine; NSX-dev-C ingest by 10-22; rename maps applied to τ under C-raw | 1.0 | 10-20 / 10-22 |
| WP-L (`stimuli.py`, `evals.py`, `scripts/reselect_label_weight.py`, `make_stimuli.py`) | VLM battery stimuli from the frozen v3 drawings: ANCHOR-v3 vs its label-off re-selection vs Z\*_J vs ELK, generated **10-29**; `reselect_label_weight.py` sweeps λ ∈ {0, 0.25, 0.5, 1, 2} on stored v3 pools under (K, S) as a sensitivity analysis (L3) | 0.25 | 10-29 |
| WP-M | method section = §2; results = §3–§5 tables; contribution branches §9 | 0.5 | — |
| **Total** | gross **≈ 14.5**; offsets ≈ −6.0 (−1.5 retired I3 label-picker work; −2.5 U2-removed pre-freeze WP-L study work: study page, OSF study registration, study-instrument tests; −2.0 production ports reuse the probe code); **net ≈ +8.5**, carried mainly by the dedicated WP-M3 agent (≈ 10 working days available 10-15 → 10-27). None of it is on the WP-A critical path | | |

### 7.2 New tests (`tests/round3/test_M3_*.py`; added to `ACCEPTANCE.md` under each owner)

| File::test | Owner | Asserts |
|---|---|---|
| `test_M3_arrangement.py::test_zsrc_seed_precedence_and_rail_exclusion` | WP-H | sources > declared in-ports > `in` names > gate-only external; rails and bodies never traversed; pair members share the minimum level |
| `::test_zsrc_matches_judge_probe_on_fixtures` | WP-H | ZS and ZL orders equal `r3/judge2/J1_lvl.py` on 3 frozen fixtures (before `decorate`) |
| `::test_zsrc_is_name_free_without_step3` | WP-H | the C-anon renaming gives the same levels up to renaming |
| `::test_arrangement_key_canonical_and_dedup` | WP-H | renaming invariance; random generator deduplicates by key |
| `::test_alt_partitions_are_stage_unions_within_kmax` | WP-H | every block is a union of stages; ≤ 16 non-capacitor devices; pairs atomic (also for ZLM) |
| `::test_decorate_satellite_and_band_rule` | WP-H | each ≤ 2-device block attaches to its most-connected larger neighbour, side by pin position; bias/reference blocks in the bottom band; never applied to LLM slots |
| `::test_level_order_generators` | WP-H/P | ZLO orders blocks by (min, median) level and sets `col_mode='level'`; ZLM merges consecutive levels within K_max |
| `::test_prox_ranks_by_straight_line_crossings_then_hpwl` | WP-H/P | ≤ 256 distinct keys; ranking reproducible; no routing call; `t_prox` logged |
| `::test_reserve_stream_shared_and_distinct` | WP-H/J | identical key sequence in both arms; disjoint from every slot generator's first draws; refill counts logged |
| `::test_titles_are_i6_role_words_in_both_arms` | WP-H/G | container titles never come from `block_words` |
| `::test_from_plan_validation_repairs` | WP-H/J | unknown ids dropped; coverage exactly once; uncovered stages appended by Z-src rank; oversize union split on stage boundaries; `attach_to` only for ≤ 2 devices; verdicts on hard pairs dropped and counted; coverage < 50% → `invalid` |
| `test_M3_blockwise.py::test_leaf_cache_reuse_is_exact` | WP-P | an order/band/mirror change re-uses leaves (0 new CP-SAT solves); same key → identical leaf |
| `::test_compose_aligns_rail_rows_across_blocks` | WP-P | supply-connected devices on the top row and ground-connected on the bottom row in every block |
| `::test_bands_mirror_and_satellite_side` | WP-P | bands, block mirror and satellite side follow the `Arrangement` |
| `::test_moves_preserve_symmetry_and_never_call_cpsat` | WP-P | every move keeps M7 pairs mirrored and the parent's pair set; the solver call counter is unchanged |
| `::test_block_local_symmetry_hard_soft_split` | WP-P | hard only for accepted diff/cross-coupled pairs with margin ≥ 0.5; the lemma holds per leaf |
| `test_M3_drawing.py::test_normalize_mirror_keeps_X_B_and_verdict` | WP-G | X, B and `verified` identical before and after; text unmirrored |
| `::test_normalize_puts_seeds_left_of_sinks` | WP-G | after normalization, the seed devices' mean x < the sinks' mean x |
| `::test_gate_side_local_search_absent_in_r3` | WP-G | `profile='r3'` never calls `_optimize_flips` |
| `::test_containers_follow_selected_arrangement_quotient_ok` | WP-G/H | one container per block with ≥ 3 devices; `quotient_ok` |
| `::test_g_nr_counts_non_supply_rail_glyphs` | WP-G/K | J′ − J equals the glyph count on non-supply rail nets with ≥ 2 glyphs |
| `test_M3_search.py::test_anchor_and_twin_differ_only_in_llm_sources` | WP-J | the config diff of the two arms is exactly {slot generator, soft-edit source, tie-break order source, direction source, bonus}; **the Arrangement field domains producible by each arm are identical** (MF2) |
| `::test_hard_pair_sets_identical_across_arms` | WP-J | in every J-route run, every candidate of both arms has the same `pairs_hard_hash` |
| `::test_matched_soft_pair_edit_counts` | WP-J | in credit runs, per circuit, the twin's soft drops/adds equal ANCHOR's validated verdict counts; a standalone twin has 0 |
| `::test_verdicts_scope_is_the_three_proposal_slots` | WP-J | ZS and reserve candidates carry the default pairs; derived moves/labels inherit their parent's pairs |
| `::test_budget_accounting_is_identical` | WP-J | both arms: ≤ 8 leaf-set slots, E = 28 (+ bonus for the twin only), refills from the shared reserve in both |
| `::test_latency_bonus_formula_net_of_prox` | WP-J | ΔE and ΔK follow §2.7 from recorded medians, minus `t_prox`; utilization rule applied; written to the result row |
| `::test_selection_and_acceptance_are_lexicographic` | WP-J | no accepted edit raises K; d\* = argmin (K, S); a label that lowers S but raises J is rejected (fixture from E19: ag1028 net30) |
| `::test_score_xl_has_no_convention_term` | WP-J | (K, S) as §2.6; the `published` config still reproduces round-2 scores (the I4 GUARD stays green) |
| `::test_tiebreak_only_on_equal_integer_K_with_bend_cap` | WP-J | the tie-break never changes K; it never adds > 2 bends; symmetric for both arms |
| `::test_round_robin_snapshot_gives_exact_prefix_rows` | WP-J | Z-twin-E and the M10/M12 rows rebuilt from the snapshot equal separate runs on 5 fixtures |
| `::test_reassigned_budget_rows_keep_E28` | WP-J/F | M10 and M12 ablations spend exactly 28 routed evaluations |
| `::test_llm_cannot_set_labels_rows_rails_titles_or_new_pairs` | WP-J | the validator strips these fields; the `PLAN_V3` schema lacks them |
| `::test_plan_v3_prompt_has_no_title_no_zs_order_opaque_cell` | WP-J | C-raw view, opaque cell name, no ZS order string, no coordinates, hard pairs not offered as questions |
| `::test_invalid_or_cachemiss_plan_falls_back_itt` | WP-J | `llm_status` is set; the slots are filled from the twin mix; the row stays in the ANCHOR arm |
| `::test_label_stage_in_eligible_space` | WP-J | the label set ⊆ `eligible`; no Z-src main-path net is labelled |
| `::test_anchor_v3_deterministic_given_cache_and_seeds` | WP-J | two runs give byte-identical drawings (offline replay) |
| `::test_per_block_routing_not_in_anchor_v3` | WP-J/F | `anchor_v3` and `anchor_v3_twin` never set `RouterConfig(hier=True)` |
| `test_M3_flags.py::test_every_component_row_has_one_flag_changing_one_field` | WP-F | each §3 flag changes exactly one config field |
| `test_M3_components.py::test_acceptance_rule_cases` | WP-K | synthetic cases: inactive → fail; LB ≤ 0 → fail; mean < m_k → fail; a guard breach → fail; fragile under leave-one-out at n < 40 → fail; otherwise keep. The same function decides the credit routes |
| `::test_screen_promotion_rule` | WP-K | promotion uses block-0 J within 0.27 of the twin, at most two, logged before credit contrasts |
| `::test_split_assignment_is_frozen` | WP-K | the split file equals the §4.4 rules (AG-fresh, H, P0 hash, MP exception, transfer set); its SHA-256 equals the logged value |
| `::test_transfer_check_and_prompt_hash_gate` | WP-K | sign/size rule on synthetic pairs; any T ∪ C prompt-hash mismatch blocks |
| `::test_result_rows_carry_m3_fields` | WP-K | the §7.1 WP-K fields are present in schema 3 |
| `test_M3_designer_gold.py::test_ltspice_designer_mirror_pairs_from_pins` | WP-I | pairs from pin geometry on 3 fixture `.asc` drawings |
| `::test_align_const_json_symmetry_pairs_load` | WP-I | ≥ 1 pair per core circuit that declares symmetry; ids map to IR devices |
| `::test_reference_acceptance_rule` | WP-I | two-way `xschem_read` validation, pin-coordinate match and `wired_pin_share` ≥ 0.5 on fixtures; a drawing with a dangling pin is rejected |
| `::test_tau_maps_names_through_craw_rename` | WP-I | τ is unchanged by C-raw renumbering |

**Superseded or retargeted** (recorded in `ACCEPTANCE.md`; never silently skipped):
- The I3 label-decision tests remain an **analysis** of the round-2 label picker, on cached replays.
- `test_I6_*` assertions that encode "H only as container placement" are read as "H default placer".
- No I4 GUARD changes: the `published` score stays the default for legacy rows.

### 7.2a Integration constraints

- C runs on the probe engine (§6.1); production pieces are needed for the decision transfer on 10-27, in the plan's
  windows: WP-H generators 10-24, WP-J `Pool` and methods 10-26 (hooks 10-23), WP-P 10-26, WP-G 10-27, WP-K
  `analyze_components` 10-23 and `transfer_check` 10-27.
- Cut options, in this order: (1) `anchor_v3_fast` (per-block routing) stays a script and runs after the freeze, for
  the scale curve only; (2) R-B and R-C code exists only at probe level unless chosen on 10-23; (3) containers off
  (plan cut-list item 4).

### 7.3 Plan decisions superseded by this file (lead sign-off: D-M5)

| Plan item | Was | Now |
|---|---|---|
| D-6 "published label weight 0.3 and convention weight 10 kept" | method score | score `xl` = (K, S) for the method; `published` for legacy rows only |
| I6 D5 | H as container placement, confirmed 10-24 | H (block-wise, flow-level rows) is the default placer; decided by M2/M3 on C |
| §1.2 "The LLM becomes an analysis result unless outcome S" | analysis | already rejected by U3; the LLM claim is §5.3's route, or E1/E2/E3 by the user's 10-16 choice |
| §4.1 development sets | AG-dev/ALIGN/LTspice as development data for decisions | exposed sets are tuning data (T); decisions on AG-fresh-C and NSX-dev-C (§4.4) |
| §4.3 ANCHOR = frozen `agent_labels` | round-2 label picker | ANCHOR = `anchor_v3`; `anchor_r2` is a continuity row |
| L1–L4 experiments | the LLM label decision | L1/L2 = analysis of the round-2 label picker (cached, Part A as registered); L3 = λ sweep on v3 pools; L4 = v3 C-anon activity check |
| I8 reference quality screen (2 raters) | rater mean ≥ 3 | automatic acceptance rule (§4.4), for NSX-dev and NSX-v1 |
| Title branches keyed to the I3 outcome (11-03) | — | keyed to the LLM credit route and its NSX confirmation (§9) |

### 7.4 NSX-v1 pre-registration amendments (to `prereg/NSX_v1.md` before the freeze)

- **§2 frozen artefacts:**
  - selection configuration `xl` = (K, S), lexicographic, no convention term;
  - prompt `PLAN_V3` (or the chosen role's prompt) with its SHA-256;
  - twin mix, budgets, the conversion rule and N_prox;
  - Z\*_J rule (lowest mean J on post-freeze AG-dev S–L, ≥ 3 stages, fixed 10-30 with C\*) and the Z\*_τ identity.
- **§5 methods:** ANCHOR-v3 (3 sample ids), Z\*_J, Z\*_τ, Z-twin, Z-twin-E, C_struct8, C_rand, C_beam, C_part,
  C_proxy, C_level, C_flat8, label-stage controls incl. C\*, ANCHOR-r2 (C-raw, 1 sample, optional), Rules-BoN(+L),
  Weave, ELK.
- **§6.2 (H2) becomes:**
  - **H-LLM-J:** J, ANCHOR-v3 < Z\*_J;
  - **H-LLM-τ:** τ, ANCHOR-v3 > Z\*_τ with J non-inferior at 0.27 (cells with accepted references; TOST ±0.10 of
    plan §6.5 kept as a secondary reading); τ_x and τ_y reported;
  - one-sided α = 0.05, author-clustered sign-flip (10,000), Holm over the two;
  - the paper's LLM claim is only the route credited (and transferred) on development data;
  - non-inferiority of V at δ = 0.03 stays; V_ind reported.
- **Reference acceptance:** the automatic rule of §4.4 replaces the two-rater screen.
- **New §6.7 (component replication):** the §3 drop-one matrix on NSX-v1 C-raw for the components frozen in. It is
  reported as it comes out, with no decision attached.
- **New H-core (secondary):** J, ANCHOR-v3 vs Rules-BoN+L (the best round-2 zero-LLM row), one-sided.
- **Unchanged:** R1 ingest, the I5 attribution family (H1 router, H2′ placement, H3′ orientation; the "anchor" placer
  is now the r3 block-wise placer), §6.5 designer agreement contrasts vs Weave/ELK, §6.6 secondary outcomes, H3 on
  C-anon with the 25% activity check.

---------------------------------------------------------------------------------------------------------------------

## 8. LLM call budget (Sonnet 5 list price $3 / $15 per M tokens; cap $75)

**Per-call cost.**
- `PLAN_V3` ≈ 3.0k in / 0.8k out ≈ $0.021. The budget uses $0.025, and $0.027 for NSX L cells.
- `RANK_V1` ≈ 2.5k in / 0.3k out ≈ $0.012.

| Item | Calls | Cost |
|---|---|---|
| **Development** (needs the go, D-M1) | | |
| R-A v3.0–v3.2 on T-core (≈ 110 M/L circuits × 3) | ≈ 330 | $8.3 |
| R-B v1–v2 on T-core, geometry part (only if triggered) | ≤ 220 | $2.6 |
| LTspice τ route under C-anon (S3 pre-read) | ≈ 48 | $1.2 |
| Final prompt on the rest of T (S tier, XL, P0-T, ALIGN/LTspice S) | ≈ 120 | $3.0 |
| Final prompt on C (AG-fresh-C 90 + NSX-dev-C ≈ 110) | ≈ 200 | $5.0 |
| NSX-dev-C D panel under C-anon (S3 decision check) | ≈ 60 | $1.5 |
| AG `anon_raw` (45), C-anon activity check | 45 | $1.1 |
| Development reserve (API errors) | — | $1.0 |
| *Development subtotal (hard cap $25)* | ≈ 1,020 | **≈ $23.7** |
| E3 only: AG-fresh-H (30) | 30 | $0.8 (from the reserve below) |
| **Confirmatory / post-freeze** | | |
| AG-dev S–L + XL final prompt (all cached from T; R-4-style guard) | 0 new | $0 |
| AG-test S–L C-raw (secondary set) | 90 | $2.3 |
| ALIGN 37 + LTspice 54, samples 1–2 (sample 0 cached from development) | 182 | $4.6 |
| ALIGN VCOs, chunked C-hier × 3 | 12 | $0.7 |
| NSX-v1 ≤ 56 cells × {C-raw, C-anon, C-desc} × 3 samples | ≤ 504 | $13.6 |
| NSX hierarchical stratum, chunked | ≈ 24 | $1.0 |
| AG C-anon: `anon_test_raw` 45 × 3 + `anon_raw` samples 1–2 | 225 | $5.6 |
| ANCHOR-r2 continuity on NSX C-raw (round-2 prompt, 1 sample; optional) | 56 | $1.1 |
| *Confirmatory subtotal* | ≈ 1,090 | **≈ $28.9** |
| **Planned total** | ≈ 2,110 | **≈ $52.6** (≤ $54 with the development cap) |
| Optional, only within the cap: X2b title effect (C-title, ≈ 520 calls) | 520 | $13 (only if the reserve allows) |
| Reserve for labelled re-runs after the freeze and E3 | — | ≥ $13 |

**Accounting.**
- This replaces the plan's §5.2 planner items (≈ $35 base, ≈ $60 with options).
- The round-2 label-picker analyses use cached replays only ($0). I3's optional live-call items are dropped.
- Spend is tracked in the `llm.py` ledger. Any batch that would push cumulative spend past $60 needs the lead's
  approval.
- The VLM budget is unchanged (plan, cap $350).

---------------------------------------------------------------------------------------------------------------------

## 9. Contribution statement under this method

**Thesis.**
- A schematic generator for analog design must return *the same circuit* as an editable EDA artifact, and make it
  readable.
- ANCHOR does both with **one mechanism**: a verified search over functional arrangements. Every candidate is an
  emitted, contract-checked file, and selection is lexicographic in crossings plus wire-replacing labels, so a label
  costs exactly one crossing.

**Contributions** (C1, C2 and C4 as in the plan; C3 sharpened; C5 conditional):
- **C1 — Design-preserving framework with a visible-only, name-bound, attribute-exact read-back contract**, run inside
  the search as the selection gate and pitch ladder, and after edits (`reverify`); checked independently by netgen.
- **C2 — Generator-level fidelity measurement** of prior generators. Unchanged.
- **C3 — Verified arrangement search, with every component earning its place.** Block-wise placement on conflict-free
  functional stages, an arrangement × seed search anchored by a source/port-BFS order with zero-LLM satellite, band,
  proxy and level-order generators, route-only moves, crossing-aware negotiated routing and a label stage at one
  crossing per symbol. Each has a pre-declared outcome, a budget-matched drop-one effect on fresh development data and
  a replication on the locked NSX-v1 set. The I5 factorial supplies the crossing/geometry attribution (amendment 2
  wording).
- **C4 — Honest evaluation protocol.** NSX-v1 is beacon-sampled and sealed. Development decisions are made on data the
  design never saw. C-raw/C-anon conditions. Designer agreement with exact chance 0 and automatic reference
  acceptance. Every LLM claim is measured against the strongest budget-matched zero-LLM controls.
- **C5 — exactly one of three branches**, fixed by §5.3 on development data:
  - **L-J:** "LLM-proposed functional arrangements lower X + Lw by [d] per circuit against the strongest zero-LLM
    arrangement search at equal routed evaluations, equal label space, equal arrangement field domains and
    latency-converted budget." NSX-v1 is reported as it comes out.
  - **L-τ:** "LLM arrangements raise agreement with designers' own drawings by [Δτ] over the best level-ordered
    zero-LLM arrangement search, at no X + Lw cost." It is never called "readability".
  - **L-0** (option E1 or E2, by the user's 10-16 choice): the paper reports, as a measured finding, that an LLM's
    semantic arrangement adds nothing measurable over a source-anchored structural order and a strong arrangement
    search. No LLM benefit claim.

**Title branches** (decided 10-28 from §5.3, revisited 11-05 after NSX):

| Branch | Title |
|---|---|
| L-J confirmed | "ANCHOR: Verified, Design-Preserving Analog Schematic Generation with LLM-Proposed Functional Arrangements" |
| L-τ | "… with LLM-Guided, Designer-Consistent Arrangement Search" |
| otherwise | the plan's default title, without "LLM" |

**The abstract's LLM sentence** for L-J or L-τ: "An LLM proposes functional arrangements that a verified search places,
routes and checks; against an identical search whose proposals come from source-anchored, level-ordered, proxy-ranked,
random, beam and partition generators at the same budget, it lowers X + Lw by [d] / raises designer agreement by
[Δτ]."

**Never claimed:**
- readability or comprehension;
- "the LLM drives the gains" beyond the measured route;
- runtime parity with Weave/ELK;
- results above 45 devices (and nothing from `anchor_v3_fast`);
- equivalence from a non-significant difference.

---------------------------------------------------------------------------------------------------------------------

## 10. Expected effects, odds and risks

### 10.1 Expected effects (development, per circuit; shrunk from single-seed probes)

| Contrast | Expected | Basis |
|---|---|---|
| ANCHOR-v3 (or Z-twin) vs ANCHOR-r2, J (AG) | −3 to −5 (8.77 → ≈ 4–5) | E1, E5, E12, E13 combined; gains are not additive |
| vs Rules-BoN+L, J | −1 to −2 (M), −2 to −4 (L) | A §7, C §7 |
| M2 block-wise | J −2 to −3.5; det-s ≈ 0.3× | E5 |
| M8 arrangement search | J −0.8 to −1.8 | E6, E7 (ZS already captures part of it) |
| M10 moves vs reassigned budget | J −0.2 to −1.0 (smaller than vs no moves) | E12 (from one placement −2.70; vs best-of-4 −0.47 n.s.) |
| M12 labels vs reassigned budget | J 0 (S), −0.2 to −0.6 (M), −0.6 to −1.6 (L) | E13, shrunk after moves and the reassignment |
| M17 satellite/band rule | B −1 to −3 at L; J ≈ 0 | E20 |
| M3 row alignment | τ_y +0.15 to +0.30 over local rows | E16 |
| **L1, H-LLM-J** (full §4.5, vs Z\*_J incl. C_proxy, symmetric refills, matched pairs) | −0.0 to −0.4; P(pass) ≈ 15–25% | E9 (−0.79 vs random, CI touching 0; one seed; part of it is diversity that the reserve and `prox` now give the twin); mean ≥ 0.27 and the B guard (E10) are hard |
| **H-LLM-τ vs Z\*_τ** | −0.05 to +0.06; P(pass) ≈ 10–20%, times P(D panel decidable) ≈ 0.6 | E8: realized ZL τ_x 0.671 > LLM 0.586; vs ZS alone a "win" (+0.23 τ_x) would be an artifact, which is why ZS is not the comparator |
| Either route passes | ≈ 20–35% | — |
| L2 direction vs Z-src | ≈ 0 where sources or declared ports exist; positive only on unseeded circuits | E8 |
| NSX-v1 power | J effect −0.3 to −0.5: 30–45%; τ +0.1: ≈ 0.9 if ≥ 30 accepted cells | A §7 |

### 10.2 Risks

| Risk | Likelihood / impact | Mitigation |
|---|---|---|
| No LLM role beats Z\* on C (U3 unmeetable honestly) | high / high | fallback ladder on T; early warning on 10-20; **D-M3 chosen by the user on 10-16**, executed on 10-26 |
| NSX-dev-C not ready by 10-22 (converter, ingest, references) | medium / high (τ route undecidable; MP insufficient) | WP-I converter and auto-acceptance due 10-22; pre-declared defaults (§4.4); the J route stands on AG-fresh-C alone |
| Probe engine not ready (F5) | medium / high | 48-hour fix window; the twin lands first and is the method under E1 |
| Production engine fails the decision transfer | medium / medium | terminal rule (§6.1): revert untransferred components; freeze ≤ 10-29 12:00 |
| C-raw re-calls weaken the LLM (the cached plans saw titles and line order) | medium / high | v3 is C-raw from its first call; cached plans are never evidence |
| Server load breaks the C-matrix schedule | medium / high | D-M2 16 workers 10-23 → 10-27; cost classes and screens; prune order §6.2 |
| Compute estimate still low (L-tier evaluations up to p90 14 s) | medium / medium | prune order; R_eff instead of wall time; S tier excluded from 1-block rows first |
| MP gold missing (ALIGN `.const.json` not yet on the server; E22) | medium / medium | WP-I due 10-20; MP-only exception; insufficient-data defaults (M7 soft, L3 ignored) |
| Symmetry fails its now-equalized J/B guards even block-local | medium / medium | soft redesign; removal with an NSX arm |
| Labels on driven nets hurt reading (`fb_broken`) | medium / low | the main path is excluded by construction; `fb_broken` reported; lead ruling D-M4 |
| Tie-break and direction inactive | medium / low | activity rule → removal; pre-label tie-break as the redesign; the method gets simpler |
| Forking paths in prompt tuning | medium / high | T/C split on fresh C; ≤ 3 + 2 versions; fixed choice rules; C touched once |
| Contamination of public circuits (LTspice, ALIGN, NSX repos) | medium / medium | C-raw + opaque names; C-anon sign checks on LTspice (T) and NSX-dev-C (decision) |

### 10.3 Decisions needed (all by 10-16; D-M6 by 10-15 if possible)

| ID | Decision | Recommended default |
|---|---|---|
| D-M1 | Go for development LLM calls from 10-17, hard cap **$25** | **approve** |
| D-M2 | Server reservation of 16 workers **10-23 → 10-27** (in addition to the plan's 10-28 → 11-05) | **approve** |
| D-M3 | **The user chooses now** which of E1/E2/E3 applies if no LLM route passes (or transfers) on C; the lead executes it on 10-26 | **E1** (architect's recommendation) |
| D-M4 | Label eligibility `g_free` minus the Z-src main path; full `g_free` only as M12's redesign | **approve** |
| D-M5 | Supersessions of §7.3 and the pre-registration amendments of §7.4, including automatic reference acceptance | **approve** |
| D-M6 | Draw AG-fresh (120 AnalogGenie circuits, §4.4) as new development data: 90 for decisions, 30 sealed for E3; ≈ $3.0 of calls inside D-M1 | **approve** |

---------------------------------------------------------------------------------------------------------------------

## Appendix — evidence files (pw-server `/media/lenovo/data2/netlist2schematic/r3/`, read-only)

| Directory | Files | Content |
|---|---|---|
| `methodA/` (920 KB) | `A_analyze_*.out`, `A_analyze23.out`, `A_probe3_*.jsonl`, `A_analyze_lt.out`, `A_p0.out`, `A_tiers.out`, `A_probe_ag_main_sl.jsonl`, `A_probe2_ag_main_sl.jsonl` | labels under J, placement hints, move search, τ on LTspice, saved runs under J; E19 and E23 inputs |
| `methodB/` (1.9 MB) | `p1*_devL.jsonl`, `p2_*.jsonl`, `p3*_lt.jsonl`, `p5b_chain.jsonl`, `p6_xl_lab.jsonl` | block-wise execution, global rows, satellites (E20), scale, chains (not used as evidence) |
| `methodC/` (632 KB) | `C_p1_logs.out`, `C_p1b_search.out`, `C_p2_final.out`, `C_p4_bridge.out`, `C_p5_an.out`, `C_p6_an.out`, `C_p7_leak.out` | component audit, arrangements, line-order leak |
| `judge1/` (60 KB) | `J1_srcbfs.py/.out`, `j1_ties.sh` | Z-src prediction τ_x; tie counts (pre-move, pre-label pools) |
| `judge2/` (140 KB) | `j2_verify.out`, `j2_tau_zero.out`, `J1_lvl.py`, `J1_lvl.jsonl`, `J1_an.out`, `j2_pool.out`, `j2_ag.out`, `j2_loo.out` | re-verification of A/B/C; zero-LLM τ predictors; realized ZS/ZL vs LLM (E8); pool diversity; B leave-one-out |
| `m3review/` (24 KB) | `probe_cov.py`, `lab_s.py`, `sel.py`, `det.py`, `peek.py` | M3 review: probe coverage and timings (E21, E23), S-vs-J label edits and selection (E19), block counts |
| `m3v3rev/` (≈ 20 KB) | `v1.sh`–`v3.sh`, `fresh.py`, `ag_fresh_dryrun.json` | this revision's re-runs of the review scripts, gold and pool checks (E22, E24), AG-fresh dry run |

---------------------------------------------------------------------------------------------------------------------

## Revision log

**Rev 2 (2026-10-15), response to the M3 review.** Facts re-checked on pw-server (`r3/m3v3rev/`): every review number
reproduced (E8 realized τ, E19 217/45/59/113 and 16/60, E21 106/33/52 ids, E22 0 `.const.json` and 39 `.sp`, E23
4.49/6.23/13.99 s). New: the AnalogGenie pool after exclusions (E24); no probe ever computed MP; netgen L1 installed.

| Item | Resolution | Where |
|---|---|---|
| MF1 pair verdicts | soft class only; scope = the 3 proposal slots; matched zero-LLM edit in the twin; L3 decided before credit; hard-pair identity test | §2.3, §2.5, §3.2, §7.2 |
| MF2 LLM-only features | zero-LLM satellite + band rule (`decorate`, M17); field-domain test | §2.3, §2.4, §3.1, §5.1 |
| MF3 proxy control | `prox` generator, C_proxy, twin-mix candidates; `t_prox` charged in the bonus | §2.4, §2.7, §5.2 |
| MF4 τ comparator | E8 corrected; ZLO/ZLM, C_level; Z\*_τ fixed on T among J-non-inferior members; τ_x/τ_y reported; odds revised | §1, §2.4, §5.2, §5.3, §10.1 |
| MF14 pool mixtures | shared reserve stream for duplicates and short plans; refill logs; diagnostics D1/D2 | §2.3, §2.4, §5.3 |
| MF6 S vs J | lexicographic (K, S) acceptance and selection; E19 | §0, §2.6, §3.3 |
| MF7 by-construction effects | M10/M12 vs reassigned-budget rows at E = 28; M13 = objective; M1 clause dropped; V_ind for M6/M14; τ guard on M10 | §3.1, §4.1 |
| MF8 credit rule | §4.5 in full for both routes; Z\*_J on the route's panel/scope/outcome | §4.5, §5.2, §5.3 |
| MF9 credited ≠ frozen | L3 → L2/L4 → final configuration → credit | §3.2, §5.3, §6.2 |
| MF15 U3 violations | per-block routing moved out (`anchor_v3_fast`); I6 role-word titles | §2.8, §3.3 |
| MF5 exposed C | exposed data → T; AG-fresh-C + NSX-dev-C decide; AG-fresh-H sealed for E3; MP-only exception | §4.4 |
| MF12 gold | automatic reference acceptance; ALIGN-public mirror by 10-20; NSX-v1 prereg amended | §4.4, §7.4 |
| MF13 MP leakage | no T ∪ C pooling; insufficient-data defaults | §4.4, §3.1, §3.2 |
| MF10 engine and dates | C on the probe engine; ports by 10-17; decision transfer + prompt-hash gate; terminal rule 10-29 12:00; plan WP windows | §6.1, §6.2, §7.2a |
| MF11 compute | cost classes, screens/promotion, prefix rows, 1-block strong-prior rows; ≈ 325 worker-hours; D-M2 resized | §3, §5.2, §6.2 |
| Feasibility | WP-M3 explicit; net ≈ +8.5 agent-days off the critical path; F1–F5 gates; D-M3 now | §6.6, §7.1, §10.3 |
| S1–S10 | tie re-measure + pre-label redesign (S1, S9); ≥ 2-block τ scope (S2); C-anon sign checks (S3); one comparator per route (S4); equal guards (S5); symmetric M9 (S6); J′ guard (S7); bonus utilization rule (S8); P0-T in tuning + PDK-name check (S10) | §3, §2.7, §4.1, §4.4, §5.2, §5.3, §6.4 |
