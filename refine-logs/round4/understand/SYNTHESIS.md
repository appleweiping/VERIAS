# ANCHOR round 4: cross-cutting synthesis

Corrections to the reader reports:
- frontend, history and metrics say ALIGN has no drawn schematics. gt_local found usable drawings for 9 of the 12 formal circuits in the pinned git store; I follow gt_local.
- R3b 4 wins / 1 loss: sign test p≈0.19 one-sided, 0.38 two-sided, with an effective n of 12 responses.

## 1. Architecture and true data flow

`run_align_deepseek.load_item` parses each deck with the strict r3 parser (generic SPICE, `title=False`). The result is a flattened `Circuit` with a complete ledger, exact parameters and a name-derived interface: no port directions, and rails from name lists. `run_align_final` → `n2s.search.run_arrangement` is a wrapper around **probe code**. `probe/m3/context.build_ctx` infers rails and structure with the vendored `proto_I6`, which still contains the R4 rail rule the design removed. It cuts I6 stages, and `matched_branches` makes every pair hard.

In the LLM arm, one PLAN_V3 call sees the netlist plus these rule outputs. It returns at most 3 stage groupings or orders, a direction and a rank; function and port roles are discarded. `unique_search` builds at most 24 unique candidates:
- ZS at two seeds;
- three proposal slots, filled by the LLM *or* by the control's proxy/partition;
- a shared random grammar;
- moves and greedy labels.

Each candidate is placed by per-block CP-SAT, realized and A*-routed, then checked by the evaluation's own certificate code; failures fall back to label-everything rungs. Selection is (K,S) with J=X+Lw, then a visibility filter, then a τ tie-break; the LLM direction then mirrors the result. Evaluation re-reads the saved file, but scores conventions with a *different* recognizer (`n2s.recognize`). **No LLM output enters any CP-SAT objective.**

## 2. Component inventory

| Component | Goal | In → Out | Measured contribution | Suspicion |
|---|---|---|---|---|
| Strict parser / ledger / flatten | Exact input | deck → IR | 39/39 decks strict. The r2 parser lost the VCO hierarchy (10 vs 144 devices). | Low |
| Name-based rails and ports | Roles | names → roles | Wrong in 4/12 prompts (`vps` missed, `vctl` made a supply). ALIGN Power/ClockPorts are never read. | **High** |
| Production recognizer (`proto_I6`) | Pairs, stages | IR → structure | 7/7 comparator gold pairs. But: 4/6 SC pairs false; R4 makes `vout` and the VGA outputs supplies; CTLE 0 pairs; no ring detected. | **High** |
| `n2s.recognize` | Same | Same | Used only by evaluation, and disagrees with production (conv_symmetry 0.5 / 0.8) | **High** (duplicate) |
| `matched_branches` (all pairs hard) | Protect matches | pairs → constraints | Soft-pair channel empty in 12/12 prompts | Medium |
| LLM PLAN_V3 | Semantic arrangement | prompt → ≤3 arrangements | 4/19/1; ΔJ −0.125; +1.67 bends; 54/576 outcomes; LLM ancestry in 8/24 selections | **High** (interface) |
| Zero-LLM search | Minimise J | arrangements → candidates | −3.17 J vs the one-shot rule; best R3-pilot arm; 2× control budget ≥ LLM in 3/4 cases | Low (the source of the gains) |
| Block CP-SAT placer | Rows, pairs, stacks | block → slots | 31–64% of the ALIGN crossing gain vs Weave/ELK. Bias drawn below the ground row; no shared axis. | Medium; duplicated in `n2s/place.py` |
| Realize + A* router | Wiring | placement → draw.io | 43–79% of the crossing gap. No rail bus; ports inside the drawing. | Low / medium |
| Certificate | Saved-file LVS | file + IR → verdict | 117/122 at the release gate, 120/120 in the R3b audit; also the search gate | Medium (independence) |
| Native EDA | External check | — | Two toy decks; never on ALIGN outputs | Medium (over-claimed) |
| G1–G6 + visibility filter | Legibility | drawing → defects | visible_full 52/122 → 118/120 | Low |
| J/K/S selection | "Readability" | drawing → scalar | 19/24 ties, 6/24 at J=0. Humans: J 1.06 vs 0.35, but 4.8 vs ~14 bends. Charges designer labels as cost. | **High** |
| τ tie-break + direction mirror | Semantics | rank → choice, flip | Changed 2/24 selections. The mirror leaves J unchanged; top/bottom blocks are ranked wrongly. | **High** (no-op) |
| Convention score C | Conventions | own recognizer | Circular; 1.0 when nothing applies; 0.927 vs 0.939 | **High**: delete |
| `designer_metrics` | Designer agreement | drawing + reference | Never run on human data | Low: needed |
| VLM critic, `labels.py`, `recognize_legacy`, stubs, containers | — | — | None (removing the critic: n.s.) | Delete |

## 3. Why LLM-free ≈ LLM-intent

**The null is overdetermined.** H1, H2 and H3 are each sufficient to produce it. So R3b shows that this pipeline *cannot reveal* LLM value, not that there is none. The arms are byte-identical in 11 of 24 pairs, which leaves only 13 pairs that any metric could separate.

**H1 (strongest): the LLM's action space is a subset of what the control already covers.**
- By design, and enforced by a test, the LLM's fields equal the grammar's domain.
- `prox_enumerate` covers every order for ≤5 blocks, and 9 of 12 circuits have 1–3 stages.
- LLM slots *replace* control proposals; 38/92 LLM attempts were duplicates.
- *Decisive tests*:
  - (a) Enumerate each circuit's full PLAN_V3-legal space with the zero-LLM engine. If the control already reaches its minimum J on ≥10/12 circuits, no plan can win on J.
  - (b) A random-valid-plan arm under the same slot rules, 3 seeds. If random ≈ LLM, the plan content is unusable through this interface.

**H2: the objective cannot see what the LLM decides.**
- J ignores order, grouping, sides and symmetry, and cannot change under a mirror. 6/24 pairs sit at J=0.
- Probe P3/P4 lost a τ-b gain of +0.115 under J.
- telescopic_ota: only the LLM arm matches the designer (m1 left of m2), at equal J.
- *Decisive test* (no rerun): score the 48 formal_v4 drawings against ALIGN-Ref (§4) on the 13 non-identical pairs.
  - If the candidate pools are archived, also measure the J-vs-agreement rank correlation within each pool.
  - If the reference metrics separate the arms where J ties, H2 is causal. If J and agreement are uncorrelated, J is the wrong objective regardless of the LLM.

**H3: the rules own structure, and the LLM cannot correct it.**
- Rails were wrong in 4/12 prompts, which caused the model's direction to be rejected in 3/10 valid plans.
- Other structure errors: CTLE pair missed, false SC pairs, no ring detected, stages cannot be split.
- The plans named the CTLE and the VGA outputs correctly, but those fields were discarded.
- *Decisive test*:
  - Hand-label E1 structure gold for the 12 circuits (rails, port roles, clocks, pairs, stages; about 1 hour, using `.const.json`).
  - Score the rules against one LLM call that outputs corrections.
  - Then rerun both arms with the gold structure. If they still tie, structure is not the bottleneck.

**H4: the names already give the answers.**
- ALIGN nets are named `vinp`, `vbiasn`, `clk`; in R1, anonymising them reversed the LLM effect (X 8.29 vs 6.22).
- *Test*: repeat the E1 scoring on anonymised decks. Does the LLM degrade less than the rules?

**H5 (secondary): execution defects.**
- 2/12 plans were truncated at 16,384 tokens (the two largest circuits), and one sample served both seeds. This affects 4/24 pairs.
- *Test*: rerun both with a larger budget, 3 samples.

Budget saturation follows from H1.

## 4. Metric audit

**What designers do that no current metric scores** (ALIGN drawings): one symmetry axis with facing pairs; each current path in one column; stages stacked or adjacent; the current-mirror "fold"; bias drawn aside and joined by name; **labels for clocks and biases** (J penalises them); rails top/bottom, inputs left, outputs right; abstraction (switches, OTA triangles, inverters); few bends, compact aspect.

**Reference use today: none.** R3b uses no reference. Round 2's LTspice `ref_agree` has three problems: board-level circuits, no chance correction, and no reflection invariance; it also did not separate methods (0.589/0.588/0.596). The METHOD_V3 τ values come from the non-preregistered `tau_designer`.

**Local GT:**
- **ALIGN-Ref:**
  - Tier A (names match): telescopic_ota, telescopic_ota_with_bias, current_mirror_ota, cascode_current_mirror_ota, switched_capacitor_filter, double_tail_sense_amplifier.
  - Tier B (topology-derived map): high_speed_comparator, five_transistor_ota, sc_dc_dc_converter.
  - Weak: CTLE, VGA. None: ring oscillator.
- **Human–human ceiling:** second drawings exist for the current-mirror OTA (`cm_ota.png`) and the SC filter.
- **Held-out circuits:** `CircuitsDatabase/Generalized_Testbenches` drawings (2s/5t/cascode/cm/lv_cas OTA), outside `examples/` and so probably unused in development.
- **NSX:** a same-family style corpus for development only.

**Candidate metrics, in priority order:**
1. Reflection-invariant τ-b with an own-slot null, reported separately for x and y (E8 shows that averaging hides the effect).
2. Mirrored-pair F1 plus symmetry-axis agreement.
3. Group contiguity, and whether designer groups are stacked or side by side.
4. Current-path column alignment and port-side agreement.
5. Label-net F1 against the designer's labels, replacing Lw as a cost.
6. `conventions_gt` computed with gold structure.
7. Bends and aspect ratio.

**Rules:** content-free baselines and the ceiling, relative tolerances, abstracted devices masked, transcriptions frozen before scoring; with N=9 this is a per-circuit pilot.

## 5. Correctness risks to close before a "near-zero-error" claim

1. **Common-mode verifier.** It shares the parser, stencils, `railspec` and implied-bulk rule with the generator. Fix: run xschem + netgen on every saved ALIGN output, taking attributes *from the drawing* (about 100 lines of glue).
2. **Unmeasured false-accept rate, while the verifier is also the search gate**, so blind spots get selected for. Fix: run `mutation_verify` on the 120 files and report Clopper–Pearson bounds.
3. **Parser common mode:**
   - Polarity comes from a name heuristic for 151/200 MOS devices, which is Weave's failure class.
   - `nfet_custom`-style over-matching.
   - The title-line hole.
   - Unverified `.param` precedence.

   Fix: run `simcheck.conformance` on the 39 decks; strict mode must reject undeclared polarity.
4. **Hierarchy view** leaks parameters into opaque children, and its `m` rule differs from flatten.
5. **Raw files skip the junction audit:** an unmarked 4-way junction connects in extraction but reads as a crossing.
6. **Interface lint:**
   - a plain label counts as a port;
   - floating rail or port glyphs are not linted;
   - the two read paths differ.
7. **Functional errors outside the certificate:** signals drawn as supplies (`vout`, VGA outputs). Keep *electrical* exactness separate from *functional* correctness in every claim.
8. **Narrow cases:** hidden names can satisfy behavioural references; MOS d/s is always symmetric; the reader cannot rotate, so assert no rotation is emitted.
9. **Reproducibility:** the docs describe the `n2s` engine while production runs probe code, and the bulk4 ablation crashes.

## 6. Bounded round-4 recommendations

**0. User decisions.** The round-3 rule U3 ("the LLM must give the best results") conflicts with the round-4 goal and with ARIS ("no effect is a finding"); the plan must allow a null. Same-family (Opus) review is provisional. Round-4 LLM calls use Opus 5.5, so any LLM rerun also changes the model and must not be compared head-to-head with the R3b DeepSeek numbers without saying so.

**1. Evaluation first** (no API):
- Freeze ALIGN-Ref, the E1 gold and the held-out drawings.
- Score the formal_v4 drawings (H2).
- Reference metrics are primary; J, bends and visibility are secondary.

**2. Component ablations on the 12**, each scored on the reference metrics, J and `verified`:
- R4 off;
- hard → soft pairs;
- grammar, moves, labels and filter each removed;
- tie-break and mirror off;
- leaf CP-SAT vs the `template` placer.

No effect means delete or redesign.

**3. LLM diagnostics:** H1 (a)/(b) and H3/H4. These decide whether an LLM channel is worth building.

**4. Only if step 3 finds LLM-unique information:**
- The LLM outputs **structure corrections** (rails, roles, clocks, stage splits, extra pairs) and **designer choices** (port sides, label nets), all validated by topology checks.
- Proposals are added *on top of* the full control budget, and the control is also reported at 2× budget.
- A Designer–Reviewer loop is tested only as **local, verified edits** scored by reference metrics. It must beat the R2 critic null, the matched zero-LLM search and a random-edit control.
- Tune on NSX or held-out data, never on ALIGN-Ref.

**Keep:** parser and ledger, certificate, realize and router, zero-LLM search, visibility filter, `designer_metrics`.

**Fix:** read declared rails and ALIGN power/clock ports; one loader; **one recognizer for generation and evaluation**, without R4; clock- and degeneration-aware seeds; inverter and ring detection.

**Delete:** duplicate recognizer, placer and arrangement modules; dead stubs and the VLM critic; score C and Lw-as-cost from reported tables; the mirror and tie-break as claimed "LLM channels".

**Correctness:** close §5 items 1–5 before claiming "near-zero error".

**Do not** add machinery, LLM calls or multi-LLM roles before steps 1–3 report.
