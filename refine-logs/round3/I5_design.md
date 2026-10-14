# I5 — Sharpen the method contribution against prior work; factorial component attribution (FINAL design, round 3)

Owner: I5. Status: final, frozen after the second review. Date: 2026-10-14.
Deadlines: DAC 2027 abstract 2026-11-11, full paper 2026-11-18.
Positioning (decided earlier): ANCHOR is a netlist-to-schematic **framework**. Its output must keep the whole design
(models, parameters, multiplicity, controlled-source references, fixed port bindings) and must be usable in later EDA work.

This file replaces the version written at 00:32 today. That version and the analysis JSON disagreed in several places
(symmetry fix, Weave row, router levels, schedule). This is the single frozen design. Section 4 maps every review item to
a change.

---

## 0. Summary

1. **What round 2 claims vs. what the data show.**
   - The paper credits its gains to "analog conventions as solver constraints" and reports only whole-system comparisons
     ("84%/91% fewer crossings than Weave/ELK", intro.tex:46-48).
   - New measurements in this stage (§2.4 A) use the round-3 certificate prototype, treat orientation as its own factor,
     and resolve nets geometrically. On AnalogGenie (n=39 with all cells certified, log scale), the gap from native
     ELK/Weave drawings to ANCHOR splits as follows:

     | Step | Share of gap, ELK | Share of gap, Weave |
     |---|---|---|
     | Rail representation in ELK's crossing count | 17% | 0% |
     | ANCHOR realization with a crossing-blind router | 24% | 2% |
     | **Crossing-aware negotiated routing** | **43%** | **79%** |
     | Gate-side orientation | 4% | 6% |
     | **Convention placement** | **11%** | **12%** |

     Same-net crossings are under 1% of either native count on AnalogGenie.
   - On ALIGN core (n=19, exploratory, seen in development) the order changes. Routing is 51% / 65% of the gap, and
     convention placement 31% / 64%: GMR 1.54 against the ELK order and 1.97 against the Weave order, both significant.
   - Routing is the largest single contributor on both families. The placement contribution is **dataset-dependent**:
     on AnalogGenie, convention placement buys no crossings against a reduced-convention CP-SAT placement (GMR 0.91
     [0.81, 1.03]); it buys adherence, bends, compactness and base-pitch drawability.
2. **What prior work already has, and what it does not.**
   - Already in prior work: read-back verification and a safe-mode ladder (Weave); building-block-aware placement with
     EDIF export (Hsu & Lin, via the same authors' patent); A*, PathFinder and CP-SAT; LVS with property and pin
     matching (Netgen, Calibre); parameter-complete SPICE import (Virtuoso Spice In, per vendor and community
     documentation).
   - Measured gaps in the closest generator (Weave):
     - **(a) Attributes.** Weave's own verifier detects 0/97 value edits, 0/79 model edits and 0/66 nmos↔pmos swaps.
       Fed the *true* ALIGN netlists, Weave draws **234/567 transistors with the wrong polarity**: it guesses polarity
       from the model name, so `p`, `pfet` and `plvt` become NMOS. **16 of the 32 circuits its verifier calls MATCH are
       affected.** It also drops the MOS instance parameters (w, l, nf, nfin, m) on every transistor.
     - **(b) Port interface.** Weave's output names no signal or port net: 0/226 AnalogGenie and 0/182 ALIGN port nets.
     - Its check is name-aware for what it does carry. It detects 100/102 instance swaps, 65/65 rail-flag swaps and 13/13
       swaps of flagged names. The old claim that partition round trips miss label swaps is withdrawn.
   - Measured difficulty for a generic layout router: ELK's router, made to honour a given analog placement (INTERACTIVE
     strategies), produces different-net contacts (T-contacts, pin touches, overlaps) in 26/29 failing AnalogGenie
     drawings and 13/13 failing ALIGN drawings. It produces none on its own layering. Every failure on its own layering
     comes from our rail adapter.
3. **Frozen framing (abstract, 2026-11-11).**
   - *"An attribute- and binding-preserving netlist-to-schematic framework whose editable output is checked LVS-grade;
     a controlled attribution shows that routing under schematic contact semantics, inside a pin-exit-reserving
     realization, is the largest contributor to readability, while the contribution of analog placement conventions
     depends on the circuit family."*
   - Go/no-go on **2026-11-01**. If the certificate agrees with Netgen on the frozen E3 corpus, the paper may say
     "certified (agrees with Netgen on N mutants)". Otherwise it says "checked by an LVS-grade contract (independent
     validation pending)".
   - Novelty of verification is never claimed.
4. **Code.** Today none of this can be measured (§3). Two test files pin the fix:
   - `test_I5_component_attribution.py`: 24 fail;
   - new `test_I5_final_contract.py`: 7 fail.
5. **MVP.** 12 working days (2026-10-15 → 10-31), cut line 11-01. The external-router cell (libavoid, needs approval D1)
   is the critical path. If it is not ready, the paper drops every router-attribution sentence that names an external
   router and keeps only the self-ablation statements.

---

## 1. Problem statement

The user's point 5 has three parts.

- **The components are each known.** Read-back verification is in Weave. Building-block-based generation is in Hsu &
  Lin 2022. CP-SAT, A*, symmetry constraints and rip-up and reroute are standard techniques.
- **The ablations do not support "analog semantics drive the gains".**
  - Removing reroute hurts most.
  - Removing symmetry does not raise ANCHOR's crossings.
  - Gate-side search and islands are not significant.
- **The comparisons are whole-system.** ANCHOR is compared with Weave and ELK as wholes. Representation, placement
  constraints, router and candidate search are never controlled separately.

I5 must deliver four things:

1. One mechanism, or one handled difficulty, that prior systems do not provide, shown at **generator level**.
2. An attribution that changes one component at a time:
   - placement;
   - orientation;
   - router, including an external one;
   - representation;
   - labels;
   - search, with matched budgets.
3. Ablation switches that remove exactly the component they name.
4. A list of claims the paper may make and claims it must drop, with a fallback framing chosen now.

---

## 2. Reproduction

All new files are untracked. Nothing tracked was modified.
- Server work folder: `/media/lenovo/data2/netlist2schematic/r3/I5/` (written below as `r3/I5/`).
- Code under test: `dev/src` = HEAD 6ca9248.
- Python: `/media/lenovo/data2/anaconda3/envs/n2s/bin/python`.
- Environment: `PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2`.
- The server was shared with other agents: load average 15-62 on 40 cores.

### 2.1 Failing tests (observed today)

**File 1:** `tests/round3/test_I5_component_attribution.py` (copy: `r3/I5/test_I5_component_attribution.py`).
- Command: `bash r3/I5/fx_tests.sh`.
- Result: **`24 failed in 14.55s`**.

| Test | Observed failure |
|---|---|
| `test_noflip_removes_all_gate_side_selection` | `N2S_ABL=noflip still chose gate sides for ['M2'] (place._choose_orientations)` |
| `test_convention_penalties_have_an_ablation_switch` | `N2S_ABL=noconv has no effect` (objective 60.0 = 60.0) |
| `test_engine_config_maps_every_ablation_flag[15 cases]` | `ModuleNotFoundError: No module named 'n2s.config'` |
| `test_conflicting_symmetry_is_accounted_for_not_silently_dropped` (an empty enforced set is accepted) | `Placement records no symmetry outcome` |
| `test_placer_keeps_consistent_pairs_and_drops_conflicting_ones` | `whole-island retry without symmetry (place.py:333-335), calls=[True, False]` |
| `test_placement_routing_and_representation_are_composable` | `missing parameters ['placer', 'router', 'representation', 'cfg']` |
| `test_router_registry_has_an_external_level` | `No module named 'n2s.placers'` |
| `test_rail_representation_is_a_controlled_factor` | `No module named 'n2s.config'` |
| `test_deterministic_mode_has_no_wall_clock_cap` | `wall-clock cap in deterministic mode: [120.0] s (place.py:329)` |
| `test_crossing_counter_decomposes_rail_crossings_and_resolves_netless_wires` | `crossings_rail` / `netless_wires` missing from `readability()` |

**File 2 (new in this stage):** `tests/round3/test_I5_final_contract.py` (copy: `r3/I5/test_I5_final_contract.py`).
- Command: `bash r3/I5/fx_tests2.sh`.
- Result: **`7 failed in 22.11s`**.

| Test | Pins review item | Observed failure |
|---|---|---|
| `test_unknown_status_is_not_a_symmetry_fallback` | must_fix 5 (INFEASIBLE ≠ UNKNOWN) | `UNKNOWN was treated as 'symmetry over-constrained' (place.py:333-335): [True, False]` |
| `test_ambiguous_clique_enforces_no_pair_and_records_why` (4 equal branches on one tail = K4) | must_fix 5 (no arbitrary pair) | `clique pairs not accounted for: dropped={}` |
| `test_orientation_levels_are_explicit[none]`, `[mirror_only]` | must_fix 7 (orientation sub-factor), should_fix (define "none") | `No module named 'n2s.config'` |
| `test_contact_audit_counts_contacts_between_different_nets` | must_fix 3 (diagnose external routers) | `cannot import name 'contact_audit' from 'n2s.metrics'` |
| `test_from_drawing_reports_fidelity_and_threshold` | should_fix (slot-mapping fidelity) | `No module named 'n2s.placers'` |
| `test_selection_score_can_exclude_the_reported_outcome` | must_fix 6 (selection on the outcome) | `score() got an unexpected keyword argument 'exclude'` |

### 2.2 Saved-run statistics (analysis stage)

- Script: `r3/I5/I5_saved_runs_attribution.py`. Output: `saved_runs_attribution.txt`.
- Rules-BoN picks the minimum-crossing candidate in 80/90 (dev) and 79/90 (test) circuits; ANCHOR in 81/90 and 80/90.
- Noise floor: the identical configuration run twice differs in 1/90 (dev) and 5/90 (test) circuits.

### 2.3 Factorial pilot (analysis stage; round-2 gate)

- Script: `I5_factorial_pilot.py`. Outputs: `factorial_ag_abl.jsonl` (990 rows) and `factorial_align_core.jsonl` (440 rows).
- Factors:
  - placement: conventions, "generic" (now named reduced-convention), ELK placement mapped to slots, Weave placement
    mapped to slots;
  - router: rrr4, rrr0, blind0;
  - labels: none, LLM;
  - candidates: K = 1 or 4 (CP-SAT placements only).
- Every cell was judged by `graph.equivalent(...,"strict")`, the round-2 contract.

### 2.4 New checks in this stage (all in `r3/I5/`, prefix `fx_`)

| Script | Output | Settles |
|---|---|---|
| `fx_cert_factorial.py`, `fx_cert_analyze.py` | `fx_cert_ag.jsonl` (2250 rows), `fx_cert_ag_analysis.txt`, `fx_cert_align.jsonl`, `fx_cert_align_analysis.txt`, gzipped drawings in `fx_cert_art/` | must_fix 7, 8; should_fix 2, 4 |
| `fx_elk_diag.py`, `fx_elk_diag_an.py`, `fx_inspect.py`, `fx_inspect2.py` | `fx_elk_diag_{ag,align}.jsonl`, `*_analysis.txt`, `fx_inspect*.txt` | must_fix 3 (ELK or adapter?) |
| `fx_weave_fidelity.py`, `fx_wf2.py` | `fx_weave_fidelity.{jsonl,txt}` | must_fix 1, 3 (generator-level fidelity) |
| `fx_kselect.py` | `fx_kselect.txt` | must_fix 6 (search effect on held-out outcomes) |
| `fx_clique.py` | `fx_clique.txt` | must_fix 5 (ag1197 structure) |
| `fx_x2.sh` (reads `tools/weave/cli/verify.js`, `core.js`) | console | must_fix 1 (what Weave's check compares) |

#### A. Factorial cells re-run under the round-3 certificate prototype, with orientation as a factor (`fx_cert_*`)

**Setup.**
- Certificate: `r3/I2/final/I2_verify_v2.verify` (I2's prototype of the round-3 contract):
  - a total device bijection by visible instance name;
  - name-anchored nets;
  - port and rail completeness;
  - policy `single_ground` (the round-2 rail alias). The `strict` policy is recorded too.
- The pitch ladder is gated by the certificate (rung `rung_r3`). The round-2 gate is recorded alongside (`rung_r2`).
- Orientation levels:
  - `default`: every device in its default orientation, no pair mirroring, no local search;
  - `native`: flips copied from the ELK/Weave drawing;
  - `heur`: `_choose_orientations`;
  - `anchor`: `heur` plus `_optimize_flips`, the shipped behaviour.
- Placements: cpsat_conv, cpsat_reduced, elk_slot, weave_slot.
- Routers: rrr4, rrr0, blind0.
- Labels: none everywhere; the LLM label cell at (anchor, rrr4).
- Slot-mapping threshold sensitivity: 30 / 45 / 70 px.
- Islands off, no label fallback.
- Crossings are decomposed with nets resolved geometrically.

**AnalogGenie ag_abl (n=45; 2250 rows, 0 errors).**

**Certificate.**
- 39/45 circuits pass the certificate in **every one of the 50 cells**.
- The 6 failures are the same circuits in every cell: ag0851, ag1819, ag2302, ag2400, ag2459, ag2617.
  - All 6 pass the round-2 gate.
  - The r3 failure reason is always `implied_bulk_unresolved`: a 3-terminal MOS symbol whose bulk must be "the unique
    named net carrying a rail glyph", but ANCHOR draws an unlabelled ground glyph.
  - This is an I2/I7 realization-policy issue, not a factor effect.
- When both gates pass, the ladder rung is the same in 1940/1950 rows. In 10 rows the certificate needs a wider pitch.
- Base-pitch (rung 0) rate under the certificate: conventions 39/45, reduced 21/45, elk_slot 26/45, weave_slot 26/45.

**Contrasts.** Geometric-mean ratio (GMR) of (1+X), circuit-bootstrap 95% CI, Wilcoxon p, complete case n=39. ITT
bounds, with failures imputed as 0 and as the circuit's maximum, coincide here because the failures are common to all
cells.

| Contrast (rrr4 unless stated) | GMR [95% CI] | worse/better | p |
|---|---|---|---|
| **Orientation:** none / anchor, cpsat_conv | 1.16 [1.07, 1.28] | 23/6 | 0.0029 |
| none / anchor, elk_slot | 1.05 [0.97, 1.13] | 19/7 | 0.23 |
| none / anchor, weave_slot | 1.05 [0.93, 1.18] | 17/12 | 0.52 |
| none / anchor, elk_slot, blind0 | 1.10 [1.04, 1.17] | 24/6 | 0.0015 |
| heur / anchor (local search only), cpsat_conv | 1.01 [0.99, 1.06] | 2/3 | 0.81 |
| **Router:** rrr0 / rrr4 (every P × O) | 1.29 – 1.36 | 26–30 / **0** | ≤ 8e-6 |
| blind0 / rrr4 (every P × O) | 1.58 – 1.92 | 29–36 / **0** | ≤ 1.2e-6 |
| **Placement** (O=anchor): reduced / conv | 0.91 [0.81, 1.03] | 11/19 | 0.14 |
| elk_slot / conv | 1.16 [1.03, 1.31] | 20/8 | 0.031 |
| weave_slot / conv | 1.10 [0.98, 1.25] | 18/10 | 0.14 |
| Placement at O=none: reduced / conv; elk / conv; weave / conv | 0.92; 1.04; 0.99 | – | all ≥ 0.1 |
| **LLM labels:** none / LLM, at each of the 4 placements | 1.17 – 1.19 | 15–20 / 1–3 | ≤ 7.4e-4 |

- The LLM labels cost +3.05 to +4.56 label symbols.
- The saved ELK and Weave drawings contain **no mirrored devices** (0 `flipH`). So O=native coincides with O=none for
  both baselines.
- Slot-mapping threshold (30 / 45 / 70 px):
  - ELK placements are identical at all three thresholds.
  - Weave: GMR 1.00 [0.93, 1.06] (30 px) and 0.99 [0.94, 1.02] (70 px).
  - Fidelity: median tau_x 0.98 (ELK) / 0.94 (Weave), median tau_y 0.95, minimum 0.71.
- Reproduction of the pilot's round-2 crossings at (anchor, rrr4, K=1): 171/180 identical, 9 differ (5%). This is the
  noise band.

**Decomposed gap** (n=39 circuits certified in every needed cell; mean of log1p; each step's share of the total log gap):

| Step | ELK GM(X) | ELK share | Weave GM(X) | Weave share |
|---|---|---|---|---|
| native drawing, all proper crossings | 24.10 | – | 14.01 | – |
| native, different-net only | 23.90 | 0.6% | 13.90 | 0.9% |
| native, different-net, rail-involving excluded (a counting step) | 18.75 | 17.3% | 13.90 | 0.0% |
| same device order on ANCHOR's slot grid + ANCHOR realization (local rails, pin exits, terminals, ladder), crossing-blind A*, native orientation | 13.24 | 24.4% | 13.63 | 2.2% |
| + negotiated crossing-aware routing (rrr4) | 7.01 | **43.0%** | 6.61 | **79.4%** |
| + ANCHOR orientation (O=anchor) | 6.64 | 3.5% | 6.27 | 5.5% |
| + convention CP-SAT placement | 5.59 | 11.0% | 5.59 | 12.0% |

Over the 2×2 of orientation (native → anchor) × router (blind0 → rrr4) at the slot placement, the Shapley shares are:
router 89% / 92%, orientation 11% / 8%.

#### A2. ALIGN core under the certificate (n=20; 1000 rows, 0 errors; `fx_cert_align_analysis.txt`)

**Certificate.**
- 19/20 designs pass in **every** cell. The one failure is the same in every cell (implied bulk).
- When both gates pass, the ladder rung is the same in 920/950 rows. In 30 rows the certificate needs a wider pitch.
- Base-pitch rate under the certificate: conventions 17/20, reduced 15-16/20, elk_slot 15-16/20, weave_slot 14-17/20.

**Contrasts** (GMR of (1+X), n=19, complete case = ITT here):

| Contrast (rrr4) | GMR [95% CI] | worse/better | p |
|---|---|---|---|
| Orientation none / anchor, cpsat_conv | 1.16 [0.96, 1.45] | 11/4 | 0.16 |
| none / anchor, elk_slot | 0.92 [0.75, 1.13] | 5/10 | 0.38 |
| none / anchor, weave_slot | **0.84 [0.74, 0.94]** (ANCHOR's gate-side rule *hurts* on Weave's order) | 2/10 | 0.01 |
| Router rrr0 / rrr4 (every P × O) | 1.18 – 1.43 | **0 worse** | ≤ 0.002 |
| Router blind0 / rrr4 (every P × O) | 1.36 – 2.04 | **0 worse** | ≤ 0.001 |
| **Placement** (O=anchor): reduced / conv | **1.55 [1.11, 2.18]** | 10/6 | 0.058 |
| elk_slot / conv | **1.54 [1.10, 2.10]** | 14/3 | 0.031 |
| weave_slot / conv | **1.97 [1.40, 2.82]** | 12/4 | 0.0032 |
| Placement at O=none: reduced; elk; weave (each / conv) | 1.45 (p=0.031); 1.22 (0.33); 1.42 (0.022) | – | – |
| LLM labels none / LLM (4 placements) | 1.22 – 1.39 | 6–8 / 0–1 | ≤ 0.031 |

- The LLM labels add +5.1 to +7.3 label symbols.
- Slot-mapping threshold: insensitive (GMR 1.00). Fidelity: median tau_x 1.00 (ELK) / 0.97 (Weave), tau_y 0.94-0.95.
- Reproduction of the pilot: 80/80 identical.

**Decomposed gap** (n=19, log1p shares):

| Step | ELK GM(X) | ELK share | Weave GM(X) | Weave share |
|---|---|---|---|---|
| native, all proper crossings | 17.88 | – | 12.51 | – |
| native, different-net only | 17.87 | 0.1% | 12.11 | 2.8% |
| native, rail-involving excluded | 15.47 | 9.8% | 12.04 | 0.5% |
| slot order + ANCHOR realization, crossing-blind A*, native orientation | 12.62 | 13.6% | 14.38 | **−15.6%** |
| + negotiated crossing-aware routing | 5.68 | **51.2%** | 6.76 | **64.7%** |
| + ANCHOR orientation | 6.24 | −5.8% | 8.26 | −16.7% |
| + convention CP-SAT placement | 3.70 | **31.1%** | 3.70 | **64.3%** |

Shapley over orientation × router at the slot placement: router 102% / 120%, orientation −2% / −20%.

**Reading.**
- Routing is the largest single contributor on both benchmark families.
- The **placement contribution is dataset-dependent**: about 11-12% on synthetic AnalogGenie, where it is not significant
  against reduced-convention CP-SAT, and 31-64% on real ALIGN designs, where it is significant against the ELK and Weave
  orders. ALIGN was seen during development, so this is exploratory until NSX-v1.
- ANCHOR's gate-side rule helps on its own placement on AnalogGenie and hurts on Weave's order on ALIGN.

#### B. External router: is it ELK or our adapter? (`fx_elk_diag*`)

**Cells.** Each drawing gets a contact audit under the extraction semantics: a T-contact is a wire end on another net's
segment; a pin touch is a wire passing over a pin of another net; an overlap is a collinear overlap of two different
nets. Events are attributed to ELK-routed wires or to the adapter's rail stubs and labels.
- `native_rep`: ELK's own layering and router.
- `ia_<P>_RIGHT_stub`: ELK layered with INTERACTIVE strategies seeded with placement P. Rails are removed from the graph
  and local rail stubs are attached after layout.
- `ia_<P>_RIGHT_nodes`: the same call with rails kept as ELK nodes. The rail nodes have no seeded position.

| Cell | AG exact | AG non-exact drawings with ELK-routed contacts | ALIGN exact | ALIGN non-exact with ELK-routed contacts |
|---|---|---|---|---|
| native_rep | 45/45 | – (0 events) | 20/20 | – (0 events) |
| ia_elk_slot_stub (ELK's own order) | 14/45 | **0/31** (adapter events in 23; the other 8 have adapter-labelled rails) | 9/20 | **0/11** (adapter in 9, labelled rails in 2) |
| ia_conv_stub (ANCHOR's placement) | 16/45 | **26/29** (261 T-contacts, 172 pin touches, 156 overlaps) | 7/20 | **13/13** (103 / 79 / 31) |
| ia_elk_slot_nodes | 12/45 | 33/33 | 10/20 | 10/10 |
| ia_conv_nodes | 10/45 | 35/35 | 5/20 | 15/15 |

- Exact drawings contain **0** ELK-routed contact events in every cell.
- Every one of the 31 non-exact AG ia_elk_slot_stub drawings has at least one forced or labelled adapter rail.
- Re-running them without device flips recovers only 2/31 (`fx_inspect2.txt`). So the flip handling is not the cause.
- The 8 "no-event" cases are opens between rail labels and unlabelled ground glyphs. Their partition differences are
  shown in `fx_inspect.txt`.
- The `_nodes` variants are confounded, because the rail nodes had no seeded position. They are reported, not
  interpreted.

**Diagnosis.**
- ELK's router is contact-clean on its own layering.
- On its own (slot-regularised) order, every interactive-mode failure comes from **our post-hoc rail adapter**.
- When ELK must honour ANCHOR's convention placement, **its own routes make different-net contacts**. Under schematic
  semantics these are shorts.
- This is the difficulty that the reviewer asked us to diagnose before stating it. It is shown for one engine (ELK); the
  generic object-avoiding router (libavoid) is pending (D1).

#### C. Generator-level fidelity of the native outputs (`fx_weave_fidelity*`)

**Setup.**
- Weave is fed the **true** netlist from the IR: models; w, l, nf, nfin, m; values; controlling sources. Round 2 fed it
  placeholders (`baselines/weave.py:153-175`). The round-2 rail adaptation is kept.
- Weave's native `.asc` is read.
- ANCHOR's saved round-2 draw.io (agent_labels, A3_align) is read from visible text only.

| ALIGN main, 33 circuits | Weave native .asc | ANCHOR r2 draw.io |
|---|---|---|
| converted / own verifier MATCH | 33 / 32 | – / 32 exact under r2, 1 undecided (I2 `rescore_v2.log`) |
| transistor polarity correct | **333/567** | 567/567 |
| … inside MATCH circuits | 271/411 (**16/32 MATCH circuits have a wrong-polarity transistor**) | – |
| model string shown | 567/567 | 0/567 |
| instance parameters (w, l, nf, nfin, m) shown | **12/579** devices (only passives; MOS `k=v` tails are dropped, core.js parse of M/Q lines) | 0/579 |
| R/C values shown | 31/31 | 0/31 |
| port nets named in the output | **0/182** | 129/182 |

- The cause of the polarity errors: Weave guesses polarity from the model name by a regex (core.js M/Q branch,
  "netlists do not carry polarity"). It maps PMOS models such as `p`, `pfet`, `plvt` and `plplvt` to NMOS (examples
  from `bad_kind`). Its verifier ignores the symbol
  kind, so the MATCH stands.
- On the user's own examples:
  - divider: Weave keeps 3/3 values;
  - MOS + CCCS: `pch` becomes `nmos4`, and `w/l/m` are dropped;
  - the CCCS controlling-source name is kept as Value text.
- Today's ANCHOR is no better on attributes: its draw.io shows names only. **Neither generator preserves the full
  design in its output today.** I1/I7 must land before ANCHOR can claim it.
- `ltspice` set: the IR built from the LTspice `.asc` reader carries **no values** (params = {inst}). This is an I7 input
  gap. That set cannot be used for attribute experiments until I7 lands.

#### D. Search effect on outcomes the selector did not see (`fx_kselect.txt`)

K=4 pools are re-selected with `agent.score` minus one term, and the K=1 → K=4 change is reported on that held-out term.

| Pool | Crossings, full score | Crossings, score without crossings | Bends, score without bends |
|---|---|---|---|
| cpsat_conv, AG (n=45) | 1.137 [1.068, 1.219] p=5e-5 | **1.065 [0.984, 1.150] p=0.11** | 1.058 [1.027, 1.095] p=6e-4 |
| cpsat_reduced, AG | 1.219 | 1.096 [0.991, 1.231] p=0.15 | 1.098 p=0.0055 |
| native ELK {RIGHT, DOWN}×{1, 2}, AG | 1.159 | **0.964 [0.873, 1.065]** | 1.223 p=2.8e-6 |
| cpsat_conv, ALIGN (n=20) | 1.126 | 1.062 p=0.19 | 1.071 p=0.2 |
| cpsat_reduced, ALIGN | 1.543 | 1.413 p=0.002 | 1.363 |

Most of the best-of-K crossing gain is selection on the reported outcome.

#### E. The symmetry clique (`fx_clique.txt`)

- **ag1197** has 37 recognised symmetric pairs (35 differential). They form **one 9-device conflict component with 33
  pairs**, maximum clique 7 and maximum degree 8. Every pair shares the node VIN1, which is the LDO's supply. VIN1 is
  not recognised as a rail by name; I6's topological rail rules (R1) make it a rail.
- The other five fallback circuits (ag0311, ag0348, ag1072, ag1115, ag2302) are 3-cliques.
- I6's experiment `r3/I6/final2/symfeas_I6r.out` covers 19 r2-INFEASIBLE conflict circuits so far:
  - with I6's one-partner pairs, all 19 are FEASIBLE at deterministic time 10;
  - a tiny budget returns **UNKNOWN in 19/19**;
  - a feasible hint rescues 2/19;
  - "fix" is OPTIMAL in 19/19.
- So UNKNOWN is not infeasibility. The round-2 code (and the pilot's detector) counts it as a "symmetry fallback".

#### F. What Weave's check compares (`tools/weave/cli/verify.js`, read in full; `fin_mutation_pilot_full.txt`)

- `connectivity()` keys pins by `InstName:pinIndex` and names groups by FLAG name.
- `netlistPartition()` names ground and rail nets `FLAG:<railLabel>` and signal nets `NET:<name>`.
- `compare()` does three things:
  - it requires an identical pin set for every netlist net;
  - it checks the **name only for FLAG nets**;
  - it reports extra nets.
- `Value` is parsed but never compared.
- Its emitter writes FLAGs only on ground and rail pins (core.js:1160-1172). Rails include nets Weave classifies as rails
  and labels with derived names such as `_U10`.
- Measured: 100/102 instance swaps, 65/65 rail-flag swaps and 13/13 flagged-name swaps detected; 0/97 value, 0/79 model
  and 0/66 kind edits detected.
- ANCHOR's round-2 contract: 0/68 port swaps, 0/94 device-label swaps.
- I2's round-3 prototype: 0/751 port swaps accepted, 5/891 device swaps accepted (`r3/I2/final/mutation_v2.log`).

#### G. Prior work, checked in this stage

- **Hsu & Lin (MLCAD'22, DOI 10.1145/3551901.3556486).**
  - No open-access copy: Unpaywall redirects to the publisher.
  - USPTO 12,475,291 has the paper's first two authors (Hung-Yun Hsu, Po-Hung Lin) plus Yu-Tsang Hsieh, assignee
    AnaGlobe. It describes:
    - a checkerboard placement with current-flow levels;
    - 12 building-block types in three alignment classes;
    - PPO with reward −α·BBA − β·NC − γ·WB − δ·WL;
    - L/I/tree pattern routing (Vdd/Gnd with tree patterns) plus a line-search maze router;
    - **EDIF output** "compatible with commercial EDA tools";
    - **no LVS or netlist-equivalence check**.
  - Its evaluation uses wire bends, crossings and building-block compliance against two unnamed commercial tools.
- **Industrial import paths.**
  - Cadence Virtuoso Spice In (File > Import > Spice) maps devices through a device map (`devSelect`, `propMap := w w l
    l`) onto library symbols. It requires reference-library symbols (vendor community threads).
  - Concept Engineering SpiceVision PRO / StarVision PRO generate transistor-level schematics from SPICE for
    debugging, with parasitic (SPEF/DSPF) support (vendor news 2013-2015).
  - Neither was tested hands-on (no access).
- **Open source.** `asg` (MIT, 2020; SPICE → xschem/EESchema, aimed at qflow digital netlists): placement and
  verification are not described on its PyPI page.

---

## 3. Root cause

**(a) Claims are about the whole system; the named mechanism is never isolated.**
- Claims: intro.tex:29-48; related.tex; method.tex:29-50 (Eq. 1).
- Evidence: only whole-system comparisons (RESULTS_v2.md T3).
- The T8 ablations never switch off:
  - the convention terms;
  - the router's crossing cost or junction rules;
  - the representation;
  - orientation as a whole;
  - the placer as a whole.

**(b) The claimed mechanism has no switches.**
- `ablation.py:1-8` knows only nosym, norrr, noblocks, noislands, norails (LLM rail roles) and noflip.
- `place.py:175-176` hard-codes `W_ORDER, W_RAIL, W_STACK, W_SYM, W_HPWL, W_VSPAN, W_PORT, W_PLAN, W_WIDTH = 60, 12, 8,
  40, 2, 3, 2, 6, 1` and `W_GND = 6`.
- `use_rows` (place.py:147, 179) is never set to False by any caller.

**(c) Orientation is not a factor.**
- `place.py:347` always calls `_choose_orientations` (351-404).
- `realize.py:107-109` gates only `_optimize_flips` (517-569).
- The pilot applied ANCHOR's orientation to the baseline placements (`I5_factorial_pilot.py:job` calls
  `_choose_orientations`), and `_optimize_flips` uses `st.sym_pairs` (realize.py:546).
- So the pilot's "router + realization" share contained orientation. §2.4 A measures that part: 3.5-5.5% of the log gap
  on AnalogGenie, and GMR 1.16 on the convention placement.

**(d) Symmetry is dropped silently, and UNKNOWN is confused with INFEASIBLE.**
- `recognize.py:93-105` emits every pairwise differential pair on a shared node. ag1197's VIN1 is an unrecognised
  supply, so it gets 37 pairs.
- `symmetry_groups` (place.py:121-142) merges the pairs into shared axes.
- `place.py:333-335` re-solves the island **without any symmetry** on *any* status other than OPTIMAL or FEASIBLE,
  including UNKNOWN.
- `Placement` (place.py:35-46) cannot record the outcome.

**(e) Placement, orientation, router and representation cannot be composed.**
- `pipeline.generate` (16-24) and `agent._realize_intent` (205-227) hard-wire place → realize → `route_all`
  (realize.py:246).
- Rails (realize.py:156-178) and ports (181-212) are fixed.
- The baselines bundle their own layout, router and representation (`baselines/elk.py:46-69, 90-100`;
  `baselines/weave.py:185-203`).

**(f) Self-referential scoring.**
- `agent.score` (agent.py:181-188) contains crossings, and 79-81 of 90 selections are the minimum-crossing candidate.
- `metrics.conventions` (metrics.py:194, 268-279) scores symmetry against `recognize().sym_pairs`, and its flow, rail and
  stack terms mirror the CP-SAT objective. The independent metric is I8's.

**(g) Noise and determinism.**
- `place.py:329` keeps `max_time_in_seconds = 12·time_limit` in deterministic mode.
- Identical configurations differ in 1-5% of circuits (171/180 identical in this stage).

**(h) The crossing metric is net-agnostic.**
- `metrics.readability` (metrics.py:121-135) counts every proper crossing.
- Weave wires carry `net=""` (baselines/weave.py:97), so per-net decompositions need geometric resolution.

**(i) The baselines were not fed the full design.**
- Round 2 gave Weave placeholder models and values.
- That hid Weave's polarity guessing and its dropping of MOS parameters on real PDK netlists (§2.4 C).

**(j) The prior-work delta was never written down.**
- Where it was written, it was wrong in two places:
  - it claimed that Weave's check misses label swaps;
  - it called "native EDA output" new, although Hsu & Lin export EDIF.

---

## 4. Responses to the review

### 4.1 must_fix

| # | Item | Verified? | Change |
|---|---|---|---|
| 1 | The uniqueness argument and the Weave row contradict our own measurements | **Confirmed.** verify.js keys pins by InstName and names FLAG nets; 13/13, 65/65 and 100/102 detected. | The "partition round trips miss label swaps" claim is deleted. The unique-mechanism paragraph (§5.1) and the Weave row (§5.2) rest only on the two measured gaps plus the new generator-level facts: (a) attributes — verifier 0/97, 0/79, 0/66, and, fed true netlists, 234/567 wrong polarities, 16/32 MATCH circuits affected, MOS parameters dropped; (b) interface — 0/226 AG and 0/182 ALIGN port nets named. |
| 2 | E3 is tautological | **Accepted.** | E3 (§8.4) adds the following. **Netgen** is both oracle and competitor, run on (i) a netlist written from the extracted IR and (ii) where I7 lands, xschem's own netlister on our `.sch` export, to catch common-mode reader/writer errors. The operator list is **frozen from external taxonomies** before running (LVS error classes; image-to-netlist error classes; I7's editor actions). Hard semantics-preserving cases are added: MOS source/drain permutation, m=2 vs two parallel devices, resistor terminal swap, consistent renaming of anonymous nets, unit spellings (1k / 1000 / 1e3). The certificate's declared semantics for m vs parallel devices is fixed in advance (§8.4). **No expected rates.** If Netgen agrees everywhere, the paper says "LVS-grade", never "novel". |
| 3 | Answer "which difficulty" with a generator-level experiment; diagnose ELK failures first | **Done.** E0 pilot (§2.4 C): generator-level fidelity of native outputs. ELK diagnosis (§2.4 B): on ELK's own order every failure is our adapter's; on ANCHOR's placement, ELK-routed contacts appear in 26/29 (AG) and 13/13 (ALIGN) failing drawings. | E0 becomes a full experiment (§8.1): ANCHOR r3 / Weave / ELK adapter / asg if installable; Netgen pass; silent-corruption rate (own verifier MATCH ∧ Netgen fail). The "routing under contact semantics" difficulty is stated only with the diagnosis and only for engines measured. The adapter is fixed: rails become ELK nodes seeded next to their pins, and a contact audit runs on every external-router drawing. |
| 4 | External router and representation must be in the MVP, or the claims dropped; non-exact policy | **Accepted.** | MVP-2 includes: **elk_ia** (feasible now; adapter fixed); **libavoid** (if D1 is approved); and representation levels rails ∈ {stub, routed} × ports ∈ {terminal, label}. If libavoid is not certified on ≥ 90% of AG-dev by 10-24, every "router vs a generic router" and Shapley claim names only elk_ia, or is dropped (§9.2). Non-exact policy: certificate pass is an **outcome**. Contrasts are ITT (failure ranked worst), with bounds (failures imputed as 0 and as the circuit maximum) and complete case alongside. A complete case on its own is never reported. |
| 5 | Replace the greedy consistent-subset fix; distinguish INFEASIBLE from UNKNOWN | **Confirmed** (ag1197: 9-device component, 33 pairs; I6 symfeas: tiny budget → UNKNOWN 19/19). | Symmetry comes from I6: one-partner accepted pairs, banks for ambiguous ≥3-way nodes (an N-way row with equal pitch, no pair symmetry), and `uncertain_pairing` composites. Interim rule while I6 is not merged: **a conflict component enforces no pair**; all its pairs are recorded `ambiguous_conflict`. There is no greedy or confidence pick. Status taxonomy: UNKNOWN → re-solve with the I6 lemma hint and a larger budget, recorded as `unknown_*`, symmetry kept. INFEASIBLE → drop only the infeasibility-core group (assumptions), recorded `infeasible_core`. The whole-island no-symmetry retry is deleted. Tests: existing file (empty set accepted) plus the new K4-clique and UNKNOWN tests. |
| 6 | Circular claims; budgets | **Confirmed and measured** (§2.4 D). | Convention adherence is reported **only** with I8's independent metric. The K effect is reported on held-out outcomes (score minus that term); crossings under full-score selection are labelled "selection on the outcome". Budgets are matched: ELK and Weave placements get K placements from K native layouts (ELK {RIGHT, DOWN}×{seed 1, 2}; Weave SAFE_MODES); CP-SAT gets seeds 0-3; all are selected by the same score. |
| 7 | "Same ELK/Weave placements" and the 82-96% headline; orientation and native-count inflation | **Confirmed and recomputed** (§2.4 A). | The wording becomes "ELK's/Weave's device order mapped to ANCHOR's slot grid (fidelity: median tau_x 0.94-0.98, tau_y 0.95)". The decomposed log-scale table replaces the 82-96%. On AnalogGenie: rail counting 17% (ELK), realization 24% / 2%, routing 43% / 79%, orientation 3.5% / 5.5%, placement 11% / 12%. On ALIGN: routing 51% / 65%, placement 31% / 64%, orientation −6% / −17%. Same-net crossings are under 1% on AnalogGenie and 25% for Weave on ALIGN (fin_xcount_resolved; 2.8% in the n=19 log decomposition). Orientation is its own factor everywhere. |
| 8 | Re-run the factorial under the r3 certificate | **Done with I2's prototype** (§2.4 A, A2). 39/45 AnalogGenie and 19/20 ALIGN pass in every cell; the failures are identical across cells (implied bulk); the ladder rung changes in 10/1950 and 30/950 rows. | MVP-3 re-runs E1 under the production certificate (I1/I2). The ladder gate is the certificate. `rung_cert`, `rung_r2`, `cert_ok` and `exact_topo` are recorded per row. |
| 9 | Cut line and fallback framing | **Accepted.** | The framing is frozen now (§0.3, §9.3). Go/no-go is 2026-11-01. The abstract is written so that every sentence holds in both branches. |
| 10 | Complete the prior-work comparison | **Partly done.** Patent checked; no OA copy of the paper; Virtuoso Spice In, SpiceVision and asg documented. | The delta table (§5.2) marks each cell's source. "Not stated" is used only for sources read in full. D10 asks for ACM access and for anyone with Virtuoso or SpiceVision. The stated delta is "readability rewrites under an LVS-grade certificate", not fidelity alone. |

### 4.2 should_fix (all adopted)

1. **Shapley fully specified** (§8.2): value function, reference levels and cell set. Variance shares are dropped.
   blind0 is reported only as a labelled self-ablation, never as the "router" reference.
2. **Placement level names.** "Reduced-convention" is the pilot's generic level. A new "convention-free" level also
   removes stacks and pair flips and sizes the rows without the current-flow chain.
3. **Islands.** I6 removes `island_split` (rule L1), so the shipped round-3 system has no islands. E1 runs the shipped
   configuration inside the same harness. The islands factor is dropped, and no chained cross-harness paths are used.
4. **Slot-mapping fidelity and threshold sensitivity** are published (§2.4 A: insensitive). A continuous-coordinate path
   comes with libavoid (E1-R).
5. **Statistics.**
   - Primary family = 3 contrasts with Holm; everything else is exploratory.
   - "n.s." is reported with CIs, never as "no effect".
   - ALIGN results are labelled exploratory.
6. **A template placement level** ("block templates, no CP-SAT") tests the overlap with Hsu & Lin.
7. **Determinism.** A harness timeout is recorded per row. The OR-Tools version and the worker count are pinned and
   written into each row.
8. **Native-count audit** is in the MVP (E5), with nets resolved geometrically.
9. **Orientation "none"** is defined (default left-facing gate, pairs included). The gate-side effect is reported on
   transistors whose control net has other connections.
10. **One frozen design and one test contract** (two files, 31 tests).

---

## 5. Full design

### 5.1 Positioning and contribution statement

**What ANCHOR is after round 3.** A netlist-to-schematic framework that does four things.

1. It keeps the whole design in an IR:
   - device type, model, W/L/M/nf, value;
   - controlled-source references;
   - net names and fixed port bindings;
   - hierarchy instances (I1, I2, I6, I7).
2. It draws through **readability rewrites**. Each rewrite changes how connectivity is *shown*, not what it *is*:
   - wire → equal-name label;
   - rail → local rail glyph;
   - port net → terminal;
   - block → folded symbol (I6);
   - plus geometry: placement, orientation, routes.
3. It **checks the emitted editable artifact** after reading it back (draw.io, plus I7's EDA exports):
   - a name-bound device bijection;
   - name-anchored nets (ports, labels, rails);
   - attribute comparison;
   - controlled-source references resolved.

   This contract is LVS-grade by design. Its comparator class is standard LVS, and agreement with Netgen is reported.
4. It runs that check **inside the generation loop** (pitch ladder, candidate selection) and **after edits** (I7
   `reverify`).

**The difficulty it handles that measured prior generators do not** (each part is stated only as measured):

- **Fidelity of the interface and the attributes in the editable output.**
  - The closest generator (Weave) checks an instance-keyed partition with names for the nets it flags. It does not
    carry port names (0/226, 0/182).
  - Fed real PDK netlists, it silently changes device polarity (234/567) and drops MOS parameters, and its own check
    still reports MATCH (16/32 affected circuits).
  - Hsu & Lin describe no check.
- **Routing a given analog placement under schematic contact semantics.**
  - A generic layered-layout router made to honour our placement creates different-net contacts in most failing
    drawings (§2.4 B).
  - ANCHOR's realization certifies 39/45 AnalogGenie circuits in every placement cell. The 6 failures are one I2/I7
    labelling issue.
  - Whether a generic object-avoiding router (libavoid) also handles this is **E1-R, pending D1**. The claim is
    restricted until it runs.

**What is not new (the paper says so):**
- read-back verification and the safe-mode / pitch ladder (Weave);
- block-aware placement and EDA-native export (Hsu & Lin: EDIF);
- A*, PathFinder, CP-SAT;
- name- and property-aware LVS (Netgen, Calibre);
- parameter-complete netlist import (Virtuoso Spice In with device maps).

The contribution is (i) the combination above, measured at generator level, plus (ii) the first controlled attribution
of netlist-to-schematic readability.

### 5.2 Prior-work delta table (goes into related.tex; every cell has a source)

| Work | Placement | Router | Rewrites in output | Check on own output | Fidelity of output (measured or documented) |
|---|---|---|---|---|---|
| ELK layered [ELK docs] | Sugiyama layering | orthogonal, inter-layer channels; contact-clean on its own layering, contacts on a given placement (§2.4 B) | none (graph layout) | none | not a netlist tool; fidelity depends on the adapter |
| Weave 2026 [verify.js, core.js read] | elkjs layered + patterns; SAFE_MODES ladder | joint with layout | FLAGs on ground and rails only | partition keyed by InstName:pin; names for FLAG nets; Value parsed, not compared. Measured detection: 100/102 instance, 65/65 rail, 13/13 flagged names; 0/97 value, 0/79 model, 0/66 kind | LTspice .asc. Values kept (31/31). MOS params dropped (12/579 devices kept). Polarity guessed from model name (234/567 wrong on ALIGN). 0/182 port names |
| Hsu & Lin MLCAD'22 [abstract; USPTO 12,475,291, same first two authors] | checkerboard, current-flow levels, 12 block types, PPO | L/I/tree patterns + line-search maze | not described (patent) | **none described** (patent) | EDIF "compatible with commercial EDA tools" (patent). Full paper not read (D10) |
| Schemato (MLCAD'25) | LLM writes .asc | LLM | none | compile rate, GED | .asc |
| EEschematic (2025) | multimodal LLM + visual CoT | LLM | not described | none described | editable (per paper) |
| Virtuoso Spice In [community/vendor docs] | tool-defined | tool-defined | tool-specific | none for readability; LVS available in the flow | parameters via device map (w, l → properties); needs library symbols. Not tested |
| SpiceVision / StarVision PRO [vendor news] | automatic | automatic | – | – | SPICE → transistor schematics for debugging; exports fragments as SPICE. Not tested |
| asg 2020 [PyPI] | constraint-based (not described) | not described | – | not described | xschem / EESchema; qflow (digital) netlists |
| **ANCHOR r3** | CP-SAT conventions (+ hierarchy, I6) | A* + negotiated rip-up with junction rules | labels, local rails, terminals, folding | name-bound, attribute-aware, binding-aware; in the loop and after edits; agreement with Netgen reported (E3) | draw.io + SPICE + xschem/LTspice (I7). Polarity 567/567 today; models and params pending I7 |

### 5.3 Data model

```python
# src/n2s/config.py (new)
@dataclass(frozen=True)
class ConvWeights:   # round-2 values, frozen (D9)
    order: int = 60; rail: int = 12; gnd: int = 6; stack: int = 8; sym: int = 40
    hpwl: int = 2; vspan: int = 3; port: int = 2; width: int = 1; plan: int = 6
    rows_from_chain: bool = True     # R sized by the current-flow chain (place.py:161-164)

@dataclass(frozen=True)
class RouterConfig:
    name: str = "anchor"             # anchor | anchor_rrr0 | blind0 | elk_ia | libavoid | native
    rrr_iters: int = 4; cross_cost: float = 10.0; bend_cost: float = 4.0
    near_cost: float = 0.6; par_cost: float = 0.8; junction_rules: bool = True

@dataclass(frozen=True)
class Repr:
    rails: str = "stub"              # stub (local glyph on a straight stub) | routed (one glyph per rail net, routed)
                                     # | free (glyph near the pin, joined by a routed wire; external-router cells)
    ports: str = "terminal"          # terminal | label
    pitch_ladder: bool = True
    label_fallback: bool = False     # OFF in factorial cells (keeps L controlled)

@dataclass(frozen=True)
class EngineConfig:
    conv: ConvWeights = ConvWeights()
    symmetry: str = "hard"           # hard | soft | off
    gate_side: str = "heuristic+local"   # heuristic+local | heuristic | mirror_only | none | native (baselines)
    router: RouterConfig = RouterConfig()
    representation: Repr = Repr()
    llm_rails: bool = True           # legacy 'norails' -> False ('nollmrails')
    deterministic: bool = True; det_time: float = 10.0; workers: int = 2
    gate: str = "cert"               # ladder gate: cert (I1/I2 verify) | r2 (graph.equivalent strict; history only)
    @classmethod
    def from_env(cls, env=os.environ) -> "EngineConfig": ...
```

`from_env` maps the `N2S_ABL` flags. The 15 cases are pinned by the existing test.

| Flag | Effect |
|---|---|
| `noconv` | order = rail = gnd = port = 0 |
| `noorder` | order = 0 |
| `norailrow` | rail = gnd = 0 |
| `nostack` | stack = 0 |
| `noportside` | port = 0 |
| `nosym` | symmetry off |
| `softsym` | symmetry soft |
| `noflip` | gate_side = none |
| `noflipls` | gate_side = heuristic |
| `mirroronly` | gate_side = mirror_only |
| `norrr` | rrr_iters = 0 |
| `nocross` | cross_cost = 0 |
| `nojunction` | junction rules off |
| `norails` / `nollmrails` | llm_rails = False |
| `routedrails` / `freerails` / `labelports` | representation levels |
| `noblocks` | as before (`noislands` is gone with I6 rule L1) |

**New `Placement` fields** (place.py:35-46):
- `symmetry_enforced: list[pair]`
- `symmetry_softened: list[pair]` and `symmetry_soft_violation: dict`
- `symmetry_dropped: dict[pair, reason]`, with reason ∈ {`ambiguous_conflict:<devices>`, `bank:<node>` (I6),
  `infeasible_core`, `off`, `not_accepted:<I6 reason>`}
- `banks: list` (I6)
- `fallbacks: list[str]`, with codes:
  - `unknown_resolved` (re-solve with hint and 4× budget);
  - `unknown_softened`;
  - `unknown_used_hint` (lemma construction taken as is);
  - `infeasible_core:<group>`
- `solver_status`, `n_solves`, `det_time`, `time_capped` (always False in deterministic mode), `ortools_version`
- `placer`
- `fidelity` (from_drawing: `tau_x`, `tau_y`, `col_gap`, `n_cols`, `n_rows`, `merged_rows`)

**Factorial row (JSONL).**
- Levels: `id, set, n_dev, tier, P, O, R, rep_rails, rep_ports, L, K, seed, repeat`.
- Gates: `rung_cert, rung_r2`.
- Certificate: `cert_ok` (I1/I2), `exact_topo`, `exact_bound`, `exact_attr` (None when N/A), `cert_fail_reason`.
- Geometry: `crossings, crossings_diffnet, crossings_same_net, crossings_rail, bends, wirelength_per_dev, area_per_dev,
  label_wire_syms, n_labels`.
- Contacts: `contact_t, contact_pin, contact_overlap` (external routers).
- Adherence: `conv_indep` (I8) and `conv_gen` (legacy, history only).
- Records: `symmetry_*`, `fallbacks`.
- Timing and environment: `t_place, t_realize, t_route[], timeout, ortools_version, workers`, `fid_*`.

### 5.4 Algorithms

**5.4.1 Weights from the configuration.**
- `_place_single(c, st, plan, cfg)` reads every weight from `cfg.conv`.
- The defaults equal the round-2 constants. Regression gate: hm_twostage gives the same objective and slots, and
  ag_abl matches round-2 crossings in ≥ 95% of circuits (the noise band is 171/180 identical).

**5.4.2 Symmetry (final; consistent with I6 §4.6, §4.10).**
1. **Input.**
   - I6 `Structures`: accepted pairs (one-partner invariant asserted), `axis_groups`, `banks`, and composites with
     `uncertain_pairing`.
   - **Interim, until I6 merges**: take `st.sym_pairs`, build the pair graph, and find the components that contain a
     device of degree ≥ 2. Every pair in such a component is dropped with `ambiguous_conflict:<sorted devices>`.
     Nothing in it is enforced: no greedy pick, no confidence order. This is ag1197's 9-device component and the five
     3-cliques.
2. **Constraints.**
   - Pairs: same row, mirrored about the group axis, as today.
   - Banks (I6): one row, equal pitch, tail centred; no pair symmetry.
   - Self-symmetric tails: soft, `W_SYM`.
3. **Hint.** I6's feasibility lemma (C ≥ 2·#pairs ⇒ feasible) gives a constructive solution: all devices on one row, pair
   j on columns (j, C−1−j). It is added with `AddHint` to every solve.
4. **Status handling.**
   - OPTIMAL / FEASIBLE: accept.
   - **UNKNOWN** (budget exhausted without a solution; *not* a symmetry verdict), in order:
     - (a) re-solve with the hint and 4× `det_time` → `unknown_resolved`;
     - (b) if still UNKNOWN, soften the groups (slack weighted `W_SYM`) and re-solve with the hint → `unknown_softened`;
     - (c) if still UNKNOWN, use the lemma construction → `unknown_used_hint`.
   - **INFEASIBLE** (unreachable in the rule path by the lemma; reachable only via plan or LLM relations or bank
     constraints):
     - add an enforcement literal per group;
     - solve with assumptions;
     - read `SufficientAssumptionsForInfeasibility()`;
     - drop the lowest-margin group in the core → `infeasible_core:<group>`;
     - repeat until feasible.
   - MODEL_INVALID: raise.
5. `symmetry="soft"` starts with every group soft; `"off"` records every pair as dropped (`off`).
6. **Reporting.** Every outcome goes into the Placement and the result rows. Symmetry is *evaluated* against I8's ground
   truth, never against this record.

**5.4.3 Orientation levels (`cfg.gate_side`).**
- `heuristic+local` (default): `_choose_orientations` + `_optimize_flips`.
- `heuristic`: no `_optimize_flips` (round-2 "noflip").
- `mirror_only`: symmetric pairs mirrored (gates outward); every other device in its default orientation. This holds the
  symmetry convention fixed in the gate-side ablation.
- `none`: every device in its default orientation (gate/base left), pairs included. This is the orientation-neutral
  level of the baseline decomposition.
- `native`: baseline placements only; flips copied from the source drawing. The saved ELK and Weave drawings have no
  mirrored devices, so here `native` equals `none` (§2.4 A).
- The gate-side effect is reported on transistors whose control net has other connections (`side_cost` ≠ 0).

**5.4.4 Deterministic solving.**
- Solver settings: `max_deterministic_time = det_time`, `interleave_search = True`, `num_workers = cfg.workers`, **no**
  `max_time_in_seconds`.
- The OR-Tools version is pinned in `environment.yml` and written into every row.
- The harness (`run_factorial.py`) enforces a 900 s job timeout. A timed-out row is written with `timeout=true` and is an
  ITT failure.

**5.4.5 Placer registry (`src/n2s/placers.py`, new).** Every placer returns a `Placement`.

| Name | Definition |
|---|---|
| `anchor` | CP-SAT with `cfg.conv` and §5.4.2 |
| `reduced` | the pilot's level: use_rows=False, symmetry off, port sides off; keeps stack, HPWL, vspan and width; R from the chain. Named "reduced-convention" |
| `cfree` | reduced + `stack=0`, R = ⌈√n⌉ + 1 instead of the chain, `gate_side=none`. Named "convention-free" |
| `template` (new) | see below |
| `elk` / `weave` | layout-only runs of the baselines, then `from_drawing` |
| `from_drawing(source, col_gap=45)` | slot mapping ported from `fx_cert_factorial.slotify_t`: x-clusters to columns, within-column y order kept, rows aligned by the median gap. Returns `fidelity` (Kendall tau-b of x and y order, threshold, merged rows) and the source flips |
| `hier` | I6 `place_hier`, after the MVP |

**`template`** places recognised blocks by fixed templates, with no CP-SAT. It is a building-block placer in the spirit
of Hsu & Lin, not a reimplementation of it.
- Stages are ordered left to right by I6's signal flow, with bias blocks leftmost.
- Inside a stage:
  - a pair or composite goes on one row with its tail centred below;
  - a mirror load goes on the row above, mirrored;
  - a cascode is stacked vertically;
  - a bank is one row at equal pitch;
  - other devices go on the row of their current-flow level (`analyze_devices`).
- Columns are packed greedily.
- It tests "building-block templates" directly against CP-SAT.

**5.4.6 Representation inside `realize`.**

`realize(c, pl, st, ..., router='anchor', representation=Repr(), cfg=None)`
- `rails=stub`: today's code (realize.py:156-178).
- `rails=routed`:
  - one VDD glyph per supply net above the drawing and one GND glyph per ground net below it;
  - each rail is routed as an ordinary multi-pin net;
  - the glyphs are **labelled**, which also removes I2's implied-bulk failure (§2.4 A).
- `rails=free`: the glyph goes at the ring position (realize.py:404-420) and the router joins it. Used with external
  routers.
- `ports=terminal`: today's code. `ports=label`: a name label on one pin, with no terminal glyph.
- Pin-exit reservations (realize.py:135-146) are made **before** any router runs, at every level.

**5.4.7 Router registry (`src/n2s/routers.py`, new).**

Interface: `route(terms_by_net, blocked, bounds, reserved, cfg) -> RouteResult` (route.py:28-34).

- **`anchor`, `anchor_rrr0`, `blind0`**: `route.route_all` with `RouterConfig`.
  - `nojunction` lifts the `_can_enter` axis rule (route.py:185-191) and the T-only join rule (194-202).
  - Per-stage statistics: initial crossings, crossings after each rip-up round, failed nets.
- **`elk_ia`** (external; feasible now).
  - elkjs layered with INTERACTIVE cycle breaking, layering, crossing minimisation and node placement, seeded with slot
    positions and flips.
  - **Adapter fix from §2.4 B**: rails are ELK nodes **seeded next to their pin**, never post-hoc stubs or labels.
  - Placement fidelity is recorded; cells with tau < 0.8 are flagged and excluded from same-placement contrasts.
- **`libavoid`** (external; primary if D1 is approved).
  - `scripts/libavoid_route.js` runs libavoid-js in a separate Node process (LGPL, not linked).
  - Every blocked box is an obstacle; connectors are orthogonal; multi-pin nets use the hyperedge router.
  - `shapeBufferDistance = 10`, nudging on. Pin directions become connection flags.
  - The output is snapped to the 10 px grid.
  - libavoid does not move nodes, so this is the clean router-only swap. It also runs on continuous coordinates (no slot
    grid).
- **`native`**: the baseline's own drawing.
- **Every external drawing** gets `metrics.contact_audit` and the certificate.

**5.4.8 Metrics (`metrics.py`, `extract.py`).**
- `extract.wire_nets(sch) -> {wire: (root, is_rail)}`. The union-find is factored out of `extract()`, so both share one
  implementation. Ported from `fin_xcount_resolved.resolve`.
- `readability()` keeps `crossings` and adds `crossings_diffnet`, `crossings_same_net`, `crossings_rail`,
  `netless_wires` and `collinear_overlaps_resolved`.
- `contact_audit(sch, c=None) -> {t_contact, pin_touch, overlap, pin_coincide, by_origin}`. Ported from
  `fx_elk_diag.diagnose`.
  - An end-on-segment event between **collinear** segments counts once as an overlap, not as a T-contact.
  - Proper crossings are not contacts.

**5.4.9 Transparent selection (`agent.py`).**
- `score(ev, exclude=(), label_weight=..., cfg=None)`; the `label_weight` and `cfg` arguments come from I4.
- Candidate logs record per candidate: placer, router, representation, labels, seed, `cert_ok`, X, Lw, score and
  `selected`.
- Per circuit: `selected_is_minX` and `selected_is_default`.
- The analysis re-selects with `exclude=(term,)` and reports the held-out effect.

### 5.5 Changes, file by file

| File | Change |
|---|---|
| `src/n2s/config.py` (new) | §5.3 |
| `src/n2s/ablation.py` | `on()` kept; flags documented; `norails` → alias of `nollmrails`; `mirroronly` added |
| `src/n2s/place.py` | weights from cfg (175-176); symmetry per §5.4.2 (replaces 209-219 and the retry 333-335); new Placement fields (35-46); `_choose_orientations` honours `gate_side` (347, 351-404); deterministic limits (324-331); `place(..., cfg=None)` (444-453) |
| `src/n2s/placers.py` (new) | registry `{anchor, reduced, cfree, template, elk, weave, from_drawing}`; slot mapping and fidelity |
| `src/n2s/routers.py` (new) | registry `{anchor, anchor_rrr0, blind0, elk_ia, libavoid, native}`; adapters to `RouteResult` |
| `src/n2s/route.py` | `RouterConfig`; switchable junction rules (185-202); per-stage statistics; `norrr` read from cfg (313-315) |
| `src/n2s/realize.py` | `router=`, `representation=` (71-72); rails routed/free and ports=label (156-212); router via the registry (246); `_optimize_flips` gated by `gate_side` (107-109); ladder gate = certificate |
| `src/n2s/pipeline.py` | `generate(c, plan=None, *, placer='anchor', router='anchor', representation=None, labels=None, seed=0, cfg=None)` (16-24); `evaluate()` adds the certificate fields and the crossing decomposition |
| `src/n2s/agent.py` | `cfg` through `realize_intent` / `_realize_intent` (192-227); candidate logs; `score(..., exclude=())` |
| `src/n2s/metrics.py`, `src/n2s/extract.py` | §5.4.8 |
| `src/n2s/baselines/elk.py` | `layout(c, direction, seed, positions=None, interactive=False, rails='nodes', rail_seed=True)`; native path unchanged; K-candidate helper |
| `src/n2s/baselines/weave.py` | `to_ltspice_netlist(c, mode='true'|'polarity_safe')`. *true*: real models, parameters and values (E0). *polarity_safe*: NMOS/PMOS model names with the true parameters kept in a comment (E1 readability baseline, as round 2). `layout(c, mode)` for SAFE_MODES; `verify_asc(net, asc)` calls Weave's own `compare()` |
| `scripts/libavoid_route.js` (new) | §5.4.7 |
| `scripts/run_factorial.py` (new) | jobs per (circuit, placer, seed); placements shared across O/R/Rep/L; resumable JSONL; 900 s timeout; duplicate repeats; certificate gate; levels and environment written per row |
| `scripts/analyze_factorial.py` (new) | §8.2 (scipy/numpy; statsmodels optional, I8 installs it) |
| `scripts/gen_fidelity.py` (new) | E0 (§8.1), generalising `fx_weave_fidelity.py` |
| `scripts/mutation_verify.py` (new, shared with I1/I2/I7) | E3 |
| `scripts/run_bench.py` | methods `x:<placer>:<O>:<router>:<rails>/<ports>:<labels>:<K>`; `elk@K4`; `weave@modes`; `weave@true` |
| `scripts/launch_r3_factorial.sh` (new) | pins environment, workers, timeout |
| `tests/round3/test_I5_component_attribution.py`, `tests/round3/test_I5_final_contract.py` | the 31 tests of §2.1 |
| `THIRD_PARTY.md` | libavoid (LGPL-2.1, separate process) and Netgen (GPL, external tool), if approved |
| `paper/sections/{abstract,intro,related,method,experiments,results,conclusion}.tex` | §9 |

### 5.6 Interfaces

```python
EngineConfig.from_env(env=os.environ) -> EngineConfig
place(c, st=None, plan=None, *, seed=0, cfg: EngineConfig | None = None) -> Placement
PLACERS[name](c, st, *, seed=0, cfg=None, source=None, col_gap=45) -> Placement
ROUTERS[name](terms_by_net, blocked, bounds, reserved, cfg: RouterConfig) -> RouteResult
realize(c, pl, st, label_nets=(), port_nets=None, *, router='anchor', representation=Repr(), cfg=None, pitch=None) -> Schematic
generate(c, plan=None, *, placer='anchor', router='anchor', representation=None, labels=None, seed=0, cfg=None) -> (Schematic, dict)
evaluate(c, sch, st=None, gt=None) -> dict          # + cert_ok/exact_topo/exact_bound/exact_attr (I1/I2), crossings_*
metrics.contact_audit(sch, c=None) -> dict
extract.wire_nets(sch) -> dict[int, tuple[str, bool]]
agent.score(ev, exclude=(), label_weight=None, cfg=None) -> float
baselines.elk.layout(c, direction='RIGHT', seed=1, positions=None, interactive=False, rails='nodes', rail_seed=True) -> Schematic
baselines.weave.to_ltspice_netlist(c, mode='true') -> str
baselines.weave.verify_asc(net_text, asc_text) -> tuple[bool, list[str]]
```

---

## 6. Minimum viable version (deadline 2026-11-11 / 11-18)

| Step | Days | Contents | Done when |
|---|---|---|---|
| MVP-1 | 4.0 | `config.py`; weights from cfg; complete orientation levels; noconv family; `nocross`, `nojunction`; symmetry per §5.4.2 (interim rule if I6 is not merged; I6 path otherwise); status taxonomy + hint; deterministic mode; `placers.py` (anchor, reduced, cfree, from_drawing, elk, weave); `routers.py` (anchor, rrr0, blind0, native, elk_ia with the rail-seeded adapter); `contact_audit`; crossing decomposition; `generate(...)`; `score(exclude)` | both I5 test files pass (31 tests); regression: default cfg reproduces the round-2 crossings on ag_abl in ≥ 95% (noise band) |
| MVP-2 | 2.0 | libavoid router (if D1; decide at the end of day 1, else elk_ia only); representation levels (rails stub/routed, ports terminal/label); `template` placer; Weave `true` / `polarity_safe` netlists | libavoid certified on ≥ 90% of AG-dev at some rung by 10-24; otherwise the §9.2 router restrictions apply |
| MVP-3 | 1.5 (mostly compute) | E0 (ALIGN 33 + user examples + LTspice after I7), E1 core/repr/labels/search blocks on AG-dev S-L 90, AG-test 90, ALIGN core 21 under the certificate gate; E4; E5; noise repeats | all rows written; timeouts < 2% |
| MVP-4 | 1.5 | E3 with Netgen (if D2) on the frozen operator list | confusion matrices; **go/no-go 2026-11-01** |
| MVP-5 | 2.0 | analysis + paper (delta table, method, factorial table, generator-level table, mutation table, revised claims) | §9 filled with final numbers |
| Buffer | 1.0 | reruns, review | |

- **Total: 12 working days, 2026-10-15 → 10-31.**
- NSX-v1 runs (I8, confirmatory) follow I8's schedule (11-03 → 11-08) with the frozen code.
- Deferred until after the deadline:
  - the full Shapley over Rep × L × K;
  - the `hier` placer;
  - libavoid on continuous coordinates for every placement;
  - human reading tasks per factor (I4 covers labels).

---

## 7. Baseline fairness under the new rules

1. **One stage set.** Every factorial cell uses one symbol library, one realization (pin-exit reservations before routing,
   the same 4-rung ladder gated by the **certificate**, no label fallback), one certificate (I1/I2) and one metric code.
   Native drawings are reported next to the factorial cells, never mixed with them.
2. **One factor at a time.** Every contrast differs in exactly one factor. External-router cells are compared with
   ANCHOR-router cells at the same `Repr` (elk_ia at `rails=free`).
3. **Orientation stated.** Baseline-placement cells run O ∈ {none (= native here), heuristic+local}. Every number names
   its O.
4. **Budgets matched.**
   - K ∈ {1, 4} for every placer.
   - ELK: {RIGHT, DOWN} × randomSeed {1, 2}.
   - Weave: SAFE_MODES; K=1 if they do not yield distinct certified layouts (stated).
   - CP-SAT: seeds 0-3.
   - All are selected by the same score.
   - The K effect is reported on held-out terms (§5.4.9).
   - Labels: I3's policies at a matched symbol budget.
5. **Inputs.**
   - Weave gets the **true** netlist in E0 (fidelity) and the **polarity-safe** netlist in E1 (readability, so its
     drawings are not penalised for a polarity guess). Both are stated.
   - Port labels added to baselines (`annotate.fair_render`) are reported as added by ANCHOR.
6. **ELK direction RIGHT** is set in advance; DOWN is a sensitivity analysis.
7. **Slot mapping fidelity** is published for every baseline placement, with the threshold sensitivity (§2.4 A).
8. **Weights frozen** (round-2 values). Configuration, seeds and OR-Tools version are recorded in every row.
9. **Confirmatory status.** Only I8's NSX-v1 is confirmatory. AG-dev, AG-test and ALIGN are labelled "development /
   already seen".

---

## 8. Experiments

### 8.0 Outcome rules (set in advance)

- **Primary outcome per cell:** certificate pass rate (`cert_ok`), with `exact_topo` alongside.
- **Primary geometric outcome:** crossings X as the per-circuit `log((1+X_a)/(1+X_b))`. The secondary count is
  different-net crossings.
- **Always reported, never combined:** bends, area and wirelength per device, label symbols Lw, `conv_indep` (I8),
  base-pitch rate, run time, contacts (external routers).
- **Failures.** A cell that fails the certificate at every rung, or times out, is a failure.
  - Contrasts are **ITT** (failure ranked worst within the circuit; Wilcoxon on ranks).
  - **Bounds:** failures imputed as 0 and as the circuit's maximum X.
  - The complete case is reported alongside, with the excluded share. A complete case alone is never reported.

### 8.1 E0 — Generator-level fidelity (answers "which difficulty"; must_fix 3)

- **Methods:** ANCHOR r3 (draw.io + SPICE + xschem export, I7), Weave (`true` netlist), the ELK adapter, and `asg` if it
  installs (D1b). Virtuoso and SpiceVision are covered in the literature only, unless D10 gives access.
- **Sets:**
  - ALIGN main 33 (PDK-style models and parameters);
  - LTspice 54 once I7's reader keeps values;
  - I8's NSX-v1 (sky130, sg13g2);
  - the user's counterexamples.
- **Per circuit:**
  - devices present;
  - polarity correct;
  - model shown;
  - instance parameters shown;
  - values shown;
  - controlled-source references kept;
  - port names bound (I2 contract);
  - **Netgen L2 pass** (extracted netlist vs source, properties + pins);
  - the method's own verifier verdict;
  - **silent-corruption rate** = own verifier MATCH ∧ Netgen fail.
- **Pilot (done, §2.4 C):** Weave 333/567 polarity, 12/579 parameters, 0/182 ports, 16/32 MATCH circuits silently wrong;
  ANCHOR r2 567/567 polarity, 0 attributes, 129/182 ports.

### 8.1b E1 — Factorial attribution (replaces T8 and the whole-system T3 as evidence of mechanism)

| Block | P | O | R | Rep (rails/ports) | L | K | Purpose |
|---|---|---|---|---|---|---|---|
| Core | anchor, reduced, cfree, template, elk, weave | none, heuristic+local | anchor, anchor_rrr0, blind0, **libavoid** / **elk_ia** | stub/terminal (elk_ia: free) | none | 1 | placement × orientation × router; Shapley |
| Repr | anchor, elk | heuristic+local | anchor, external | {stub, routed} × {terminal, label} | none | 1 | representation |
| Labels | anchor, elk, weave | heuristic+local | anchor | stub/terminal | none, I3 policy (matched budget), LLM | 1 | labels per placement |
| Search | anchor, reduced, elk (K ELK layouts), weave (modes) | heuristic+local | anchor | stub/terminal | none | 1, 4 | budget; held-out selection |
| Native | native ELK K1/K4; native Weave (polarity-safe) K1/modes | – | native | native | – | 1, 4 | baselines |

- Sets: AG-dev S-L 90 (development), AG-test 90, ALIGN core 21, NSX-v1 (confirmatory).
- Size: about 70 realizations per circuit, so about 15k realizations and 1.4k CP-SAT solves over about 200 circuits.
  At this stage's throughput (2250 rows for 45 circuits in about 45 min on 10 workers, under load) that is about 5 h
  wall time.

### 8.2 Statistics

- **Effects:** GMR with circuit-bootstrap 95% CIs (B = 10,000), Wilcoxon signed-rank and Hodges-Lehmann estimates.
- **Primary family (Holm over 3), pre-registered; confirmatory on NSX-v1 only:**
  - **H1 router:** anchor vs external (libavoid; else elk_ia) at P=anchor, O=heuristic+local, Rep=stub/terminal (elk_ia
    at its own Rep).
  - **H2 placement:** anchor vs elk at R=anchor, O=heuristic+local.
  - **H3 orientation:** heuristic+local vs none at P=anchor, R=anchor.
  - Power at α = 0.05/3: n = 90 detects d ≈ 0.34 at 80%; NSX n ≈ 48 detects d ≈ 0.47.
  - Pilot effect sizes (AnalogGenie): router d > 1 (0 circuits worse); placement elk vs conv ≈ 0.4; orientation ≈ 0.5
    on the convention placement. ALIGN placement effects are larger (GMR 1.5-2.0); orientation there is not significant
    or reversed.
- **Everything else is exploratory:** drop-one conventions, representation, labels, K, ALIGN.
- **Shapley.**
  - Factors F = {P: elk_slot → anchor, O: none → heuristic+local, R: external → anchor} (+ Rep: free → stub when E1-R
    exists).
  - Value v(S) = mean over circuits of log1p X at the cell whose factors in S are at the ANCHOR level and the others at
    the reference level.
  - φ_f is the standard Shapley value over the 2³ cells.
  - Shares are reported as φ_f / (v(∅) − v(F)), per set and per baseline, with ITT bounds.
  - A **self-ablation variant** (R reference = blind0) is reported separately and labelled as such.
  - Variance shares and arithmetic-mean gap shares are not reported.
- **Noise band:** the seed-0 cell is repeated for every E1-core cell. Reported: the identical-drawing rate (this stage:
  171/180) and the 95th percentile of |ΔX|. Contrasts whose Hodges-Lehmann estimate lies inside the band are labelled
  "unresolved".

### 8.3 E2 — Drop-one convention ablations at a fixed router

- Fixed: R = anchor, Rep = stub/terminal, L = none, K = 1, O = heuristic+local.
- Drops: `noorder`, `norailrow`, `nostack`, `noportside`, `nosym` / `softsym`, `mirroronly` vs `heuristic+local` (the
  gate side with symmetry held fixed), and `none`.
- Each is reported only on circuits containing the structure: pairs from I8's ground truth, series stacks, named ports.
- Each is shown next to the noise band, with symmetry outcome rates (enforced, softened, dropped, banks).

### 8.4 E3 — Certificate validity (must_fix 2)

**Corpus.**
- About 200 artifacts: ANCHOR draw.io and I7 exports; Weave `.asc` (true netlists).
- The attribute operators run on circuits with real attributes: ALIGN, NSX, and LTspice after I7.

**Operators, frozen in `refine-logs/round3/I5_E3_operators.md` before any run, each with its source:**
- (a) LVS error classes (Netgen / Calibre documentation): net short, net open, device missing or extra, device type
  mismatch, property mismatch (W, L, M, nf, value), pin (port) swap or mismatch;
- (b) image-to-netlist error classes (AMSnet, Masala-CHAI, Netlistify): missed dot, phantom dot at a crossing, label
  typo, wire end short of a pin;
- (c) I7's editor actions: move or rotate a symbol, reroute, rename an internal label consistently, property edit,
  copy-paste a device, drag a label onto another wire;
- (d) the user's five counterexamples, as given.

**Hard semantics-preserving cases:**
- MOS source/drain permutation;
- **m=2 vs two parallel devices**;
- resistor terminal swap;
- consistent renaming of anonymous nets;
- unit spellings (1k / 1000 / 1e3; 1Meg / 1e6).

**Declared semantics, fixed in advance.** The certificate's `bound` level requires the instance-name bijection, so m=2 vs
two devices is *not* `bound`-equivalent. Its `electrical` level (LVS with parallel merging, as Netgen with `property
parallel enable`) is. Both verdicts are reported, and disagreements with Netgen are categorised.

**Oracle and competitors.**
- Netgen with property and pin matching:
  - (i) on `write_spice(extract(artifact))`;
  - (ii) where I7 lands, on xschem's own netlister output for our `.sch` export. This catches reader and writer errors
    the two share.
- Competitors: the r3 certificate, the r2 contract, unlabeled isomorphism, Weave's `compare()` (on `.asc`), Netgen.
- **Reported:** confusion matrices against the oracle, κ, detection per operator, false alarms on preserving edits.
- **No expected rates are written in advance.**

**Rule.** If the certificate agrees with Netgen everywhere, the paper calls it "LVS-grade (agrees with Netgen)" and claims
no novelty for the comparison itself.

**In-loop statistics over all E1 cells:**
- the rejection rate per ladder rung;
- the share of candidates the r2 check accepts but the certificate rejects (this stage: 300/2250 AnalogGenie and
  50/1000 ALIGN rows, all implied-bulk).

### 8.5 E4 — Budget-matched native baselines

- ELK K = 1 / 4 and Weave modes, in the same tables as ANCHOR K = 1 / 4 with and without the LLM.
- Crossing gains under full-score selection are labelled "selection on the outcome".
- Pilot: native ELK best-of-4 GMR 1.16 under the full score, 0.96 when crossings are held out.

### 8.6 E5 — Crossing-metric audit (in the MVP)

- Both counts (all proper crossings; different-net only).
- Rail-involving share.
- Wires with no net, resolved geometrically.
- Pilot: same-net share under 1% on AnalogGenie; 25% for Weave on ALIGN; ELK rail-involving 12.16/59.40 on AnalogGenie.

### 8.7 E6 — Run-time attribution

Per stage (CP-SAT, realization, rip-up rounds, external router, certificate), per factor level and per tier.

### 8.8 E7 — Link to human evidence (I4)

- I4's comprehension tasks run on a small matched subset for the levels with the largest geometric effects: router
  anchor vs external; labels none vs LLM.
- The paper says "geometric attribution" until I4 reports.

### 8.9 Pre-registration

Before NSX-v1 is opened, the following are committed: levels, outcome rules, primary family, Shapley specification,
noise rule and the E3 operator list. Location: `refine-logs/round3/I5_prereg.json` (hash), written at MVP-3.

---

## 9. Claims after the fix

### 9.1 Can be claimed (pilot numbers shown; final numbers from E0-E5)

1. **Generator-level fidelity.**
   - ANCHOR's editable output keeps device identity, polarity and port names. With I1/I7 it also keeps attributes and
     controlled-source references. It is checked against the source under an LVS-grade contract, in the loop and after
     edits (E0: per-circuit counts; Netgen pass).
   - Measured on the same inputs, Weave silently changes the polarity of 234/567 ALIGN transistors (16/32 of its MATCH
     circuits), drops MOS instance parameters, and names 0/182 port nets. Its own verifier compares neither attributes
     nor device kind.
2. **Certificate validity** (only if go on 11-01): the certificate agrees with Netgen on N mutants (κ = …). The r2
   contract missed 0/68 port swaps and 0/94 device-name swaps; Weave's check misses value, model and kind edits.
3. **Attribution, worded as measured** (log scale, decomposed, per family):

   | Contributor | AnalogGenie, vs ELK | AnalogGenie, vs Weave | ALIGN, vs ELK | ALIGN, vs Weave |
   |---|---|---|---|---|
   | Crossing-aware negotiated routing | 43% | 79% | 51% | 65% |
   | Convention placement | 11% | 12% | 31% | 64% |
   | ANCHOR realization | 24% | 2% | 14% | −16% |
   | Rail counting | 17% | – | 10% | – |
   | Orientation | 3.5% | 5.5% | −6% | −17% |

   - Routing is the largest single contributor everywhere.
   - Rip-up and reroute lowers crossings at every placement and orientation (GMR 1.18-1.43, 0 circuits worse, on both
     families).
   - The external-router comparison is stated only as E1-R measures it. Final numbers come from E1 and NSX-v1.
4. **Convention placement** (dataset-dependent):
   - It raises I8's independent adherence (final numbers from I8).
   - Base-pitch drawability: 39/45 AnalogGenie circuits against 21-26/45 for the other placements.
   - On AnalogGenie: GMR 1.16 [1.03, 1.31] against the ELK order, and **no reduction against reduced-convention CP-SAT**
     (0.91 [0.81, 1.03]).
   - On ALIGN (exploratory): GMR 1.54 against the ELK order, 1.97 against the Weave order, 1.55 against
     reduced-convention.
   - The sentence in the paper is decided by NSX-v1.
5. **Orientation.**
   - The gate-side choice lowers crossings on the convention placement on AnalogGenie (GMR 1.16 [1.07, 1.28]).
   - It is not significant on ALIGN (1.16 [0.96, 1.45]), and it **hurts** on Weave's order on ALIGN (0.84).
   - The local-search step adds nothing measurable (1.00-1.01).
   - So orientation is reported as a factor, never folded into "realization".
6. **LLM labels.** Crossings fall by GMR 1.17-1.19 (AnalogGenie) and 1.22-1.39 (ALIGN) on every placement, at +3.1 to
   +7.3 label symbols. This is a representation lever any engine could use. Its value to readers is pending I4; the
   controls are I3's.
7. **Search.** Best-of-4 lowers crossings by GMR 1.14 under full-score selection. With crossings held out of the score
   it is 1.07 (n.s.), and on held-out bends it is 1.06. Budgets are matched.
8. **Transparency.** Symmetry outcome rates (round 2: 6/34 AnalogGenie and 2/14 ALIGN silently dropped); noise band
   (5% of drawings differ in an identical rerun); selection = minimum-X rate.

### 9.2 Must NOT be claimed

- That the main improvement comes from analog semantic constraints or convention-aware placement.
- "84% / 91% fewer crossings", any arithmetic-mean gap share, "X% from one path", or variance shares.
- "The same ELK/Weave placement" (say: their device order mapped to our slot grid, with fidelity).
- That symmetry reduces crossings; that gate-side local search, islands or blocks help (unless E2 shows it on circuits
  with the structure).
- That partition round trips miss label swaps, or that Weave "does not preserve values" (it keeps passive values; it
  drops MOS parameters and guesses polarity).
- Novelty of read-back verification, the pitch ladder, block-aware placement, EDA-native output, A*/PathFinder/CP-SAT,
  or name- and property-aware comparison (LVS).
- "Certified" or "verified" in the full sense before the production certificate exists. "Agrees with Netgen" before E3.
- Any "router vs a generic router" or Shapley share that names libavoid before E1-R runs. If only elk_ia runs, the claim
  names ELK-interactive and its contact diagnosis.
- Readability or comprehension gains before I4. Generalisation before NSX-v1. Any convention-adherence number from
  `metrics.conventions` (self-referential).

### 9.3 Framing (frozen now; go/no-go 2026-11-01)

- **Abstract (both branches).**
  - "ANCHOR converts analog SPICE netlists into editable schematics that keep device identity, attributes and fixed port
    bindings, and checks the emitted drawing against the source with an LVS-grade, name-bound contract.
  - A controlled factorial attribution — placement × orientation × router × representation × labels × search, with
    budget-matched baselines — shows that routing under schematic contact semantics within a pin-exit-reserving
    realization is the largest single contributor to the readability gain over layered-layout generators, while the
    contribution of analog placement conventions depends on the circuit family (decided on the locked new-source set).
  - On real PDK netlists, the closest prior generator silently changes device polarity in half of the circuits its own
    check accepts."
- **Go** (the certificate agrees with Netgen on the frozen E3 corpus by 11-01): add "certified (agrees with Netgen on N
  mutants, κ = …)".
- **No-go:** keep "LVS-grade contract (independent validation pending)" and move E3 to future work.
- **If libavoid is missing:** the router sentence says "routing ... dominates relative to crossing-blind routing in the
  same realization and to ELK's interactive router".

---

## 10. Risks (with the residual attacks)

1. **"Good engineering, not research."** The measured gains come from a negotiated maze router plus a slot-grid
   realization.
   - Answer: a framework paper with (i) generator-level fidelity results against the closest generator, (ii) a
     diagnosed difficulty (contact semantics on a given placement), and (iii) the first controlled attribution in this
     area. The paper does not claim algorithmic novelty for its parts.
2. **"The certificate is routine LVS."** Accepted in the text. The delta is LVS-grade checking applied to a
   readability-rewritten editable drawing in the generation loop, plus generator-level fidelity. If Netgen is not
   installed (D2), only the fallback framing remains.
3. **"Every baseline is projected into your representation."**
   - Mitigations: the native cells; elk_ia on ELK's own layering; libavoid on continuous coordinates (if D1); slot
     fidelity and threshold insensitivity (§2.4 A); ITT and bounds for non-exact external cells.
   - Residual risk: elk_ia exactness stays low on ANCHOR's placement even after the adapter fix. That itself is the
     diagnosed difficulty, but the comparison then rests on ITT.
4. **Selection on the metric.** Handled by held-out selection (§2.4 D) and separate reporting.
5. **Self-certification** ("the same authors wrote the writer and the reader"). Handled by Netgen L1 via xschem's
   netlister (I7/I8) and second-author operators.
6. **Recogniser noise** (ag1197: 37 pairs). Handled by I6 rails/banks, the interim no-pick rule, and I8's ground truth
   for evaluation.
7. **Generalisation.** Only NSX-v1 is confirmatory. AnalogGenie is synthetic and ALIGN was seen in development.
8. **Hsu & Lin from the patent only.** Mitigation: D10. Cells are marked with their source.
9. **Weave fairness.** The polarity finding depends on PDK-style model names; Weave targets LTspice parts. It is
   reported as "on PDK netlists". E1 uses the polarity-safe input.
10. **Compute and load** (load average up to 62 in this stage). Hard timeouts, ITT, and D8 capacity.
11. **I2 implied-bulk policy.** It fails 6/45 AnalogGenie circuits in every cell (unlabelled ground glyph). The fix belongs
    to I2/I7 (label rail glyphs or draw 4-terminal symbols). Until it lands, certificate pass rates are uniform but
    below 100%.

---

## 11. Effort

- MVP: 12 working days (MVP-1 4.0, MVP-2 2.0, MVP-3 1.5, MVP-4 1.5, MVP-5 2.0, buffer 1.0), 2026-10-15 → 10-31.
- Cut line 11-01.
- Full fix after the deadline: about 6 more days (libavoid on continuous coordinates everywhere, the `hier` level, the full
  Shapley over Rep × L × K, human tasks per factor, the Virtuoso/SpiceVision rows if access is granted).

## 12. Dependencies

| Issue | What I5 needs |
|---|---|
| **I1** | `graph.verify` levels (`exact_topo/bound/attr`), attribute-carrying IR, `write_spice` |
| **I2** | the binding contract + `verify` (prototype used here: `r3/I2/final/I2_verify_v2.py`); fix of the implied-bulk / unlabelled-ground-glyph failure |
| **I3** | non-LLM label policies at a matched symbol budget |
| **I4** | `score(label_weight, cfg)`; comprehension tasks (E7) |
| **I6** | accepted pairs, banks, `uncertain_pairing`, `axis_groups`, the feasibility lemma, rail rules (ag1197's VIN1), removal of `island_split`, `place_hier` |
| **I7** | EDA exports (xschem), `reverify`, editor actions for E3, values in the draw.io, an LTspice reader that keeps values |
| **I8** | NSX-v1 (confirmatory), Netgen tooling, the independent convention metric, statsmodels |

## 13. Decisions that need the user

- **D1** Approve downloading and installing **libavoid-js** (npm, WASM; libavoid LGPL-2.1, run as a separate Node process)
  on pw-server as the external router. *(D1b: optionally `pip install asg` for E0.)* Without D1, only elk_ia is the
  external level, and the §9.2 router restrictions apply.
- **D2** Approve installing **Netgen** (conda litex-hub, apt, or the IIC-OSIC-TOOLS image; shared with I2 and I8) as the
  E3/E0 oracle.
- **D3** Adopt the frozen framing (§9.3) now. This drops the "84%/91%" headline and the convention-attribution claim from
  the abstract and intro, and sets the 11-01 go/no-go.
- **D4** Primary crossing count: all proper crossings (recommended; continuity), with different-net only as the
  pre-registered secondary.
- **D5** Baseline budget in the abstract: matched K=4 (recommended).
- **D6** Weave inputs: the true netlist for E0 (fidelity) and the polarity-safe netlist for E1 (readability). Recommended
  both; the round-2 placeholder runs become history.
- **D7** Only NSX-v1 is confirmatory (needs I8's freeze by about 10-27).
- **D8** Server capacity: 10-12 workers for about 1 day around 10-24/25.
- **D9** Keep the round-2 weights frozen (recommended).
- **D10** Institutional ACM access for the Hsu & Lin full text. Does anyone have Virtuoso or SpiceVision for the
  industrial rows? (Otherwise they stay "documentation only".)
- **D11** Accept the 12-day MVP and the reduced E1 grid (§8.1b). Alternatively drop the template placer and Repr=label
  ports to save about 1 day.

---

## Appendix A. Files written in this stage (all in `r3/I5/`, plus the local test)

**Scripts:**
- `fx_cert_factorial.py`, `fx_cert_analyze.py`;
- `fx_elk_diag.py`, `fx_elk_diag_an.py`, `fx_inspect.py`, `fx_inspect2.py`;
- `fx_weave_fidelity.py`, `fx_wf2.py`;
- `fx_kselect.py`, `fx_clique.py`, `fx_bad.py`, `fx_params.py`;
- launchers `fx_run_cert.sh`, `fx_run_elkdiag.sh`, `fx_smoke.sh`, `fx_tests.sh`, `fx_tests2.sh`, `fx_x*.sh`.

**Outputs:**
- `fx_cert_ag.jsonl`, `fx_cert_ag_analysis.txt`, `fx_cert_align.jsonl`, `fx_cert_align_analysis.txt`, `fx_cert_art/`
  (gzipped certified drawings);
- `fx_elk_diag_{ag,align}.jsonl` and `*_analysis.txt`;
- `fx_inspect.txt`, `fx_inspect2.txt`;
- `fx_weave_fidelity.{jsonl,txt}`;
- `fx_kselect.txt`, `fx_clique.txt`.

**Tests:**
- local `tests/round3/test_I5_final_contract.py` (new, 7 tests, all fail on HEAD 6ca9248); server copy
  `r3/I5/test_I5_final_contract.py`;
- `tests/round3/test_I5_component_attribution.py` (unchanged, 24 tests, all fail).

**Earlier stages (kept):** `I5_factorial_pilot.py`, `factorial_*.jsonl`, `fin_*` (gap statistics, mutation pilot, ELK
variants, resolved crossing counts, run time).

## Appendix B. Sources for the prior-work delta

- **Weave CLI:** `/media/lenovo/data2/netlist2schematic/tools/weave/cli/{weave.js, verify.js, core.js}` (read directly).
- **Hsu & Lin**, MLCAD'22, DOI 10.1145/3551901.3556486:
  - abstract via NYCU Scholars (https://scholar.nycu.edu.tw/zh/publications/automatic-analog-schematic-diagram-generation-based-on-building-b/);
  - method details from USPTO 12,475,291 (https://patents.google.com/patent/US12475291B2/en): inventors Hung-Yun Hsu,
    Po-Hung Lin, Yu-Tsang Hsieh; assignee AnaGlobe.
- **Virtuoso Spice In:** Cadence Community threads, e.g.
  https://community.cadence.com/cadence_technology_forums/f/custom-ic-design/48234/import-spice-netlist-to-schematic-problem-with-netset-property
  (device-map `propMap`, reference libraries).
- **SpiceVision / StarVision PRO:** EEJournal industry news (https://www.eejournal.com/industry_news/20130528-06,
  https://dev.eejournal.com/?p=54258).
- **asg:** https://pypi.org/project/asg/ (v1.1.0, 2020, MIT).
