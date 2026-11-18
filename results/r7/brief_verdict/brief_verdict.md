# Brief v2 verdict (dev_probe30, code 594528a4, one live draft per pair and arm)

## Verdict: a mix, mostly redundant, misleading on a few named statements; ignoring is rare and mostly justified

Brief v2 fails the component rule. Removing it leaves DF-X unchanged: brief2 0.691 against nobrief 0.689, +0.003
[-0.020, +0.026], 14/3/13. At the claim level it nets +2 instances out of 514. The three diagnoses agree on why.

**(a) Redundant: the main effect.**
- Of the 359 claim instances the brief2 draft follows, 319 (88.9%) are also followed with no brief.
- The nobrief draft follows 65.6% of all claims, and 82.8% of the claims the official drawing follows.
- The redundancy is with the rest of the request as well as with the model's own reading:
  - 82% of the brief's percentage statements repeat a house rule in the same request, 44% with the identical number.
  - 50.7% of its device-level implications are already given by an identical hint or by the transferred exemplar
    grid.
  - All 112 signal-path steps restate pin facts from the attribute table.
- About 63% of the brief's characters are instructions, restated statistics or restated pin evidence.

**(c) Misleading on a small, nameable set.** These cancel the real help (24 helped against 16 hurt and 12 lost, 6
avoided):
- **Rates are read as instructions, not as uncertainty.** That was the premise of v2. Statements the text itself rates
  below 50% are followed more with the brief (12 vs 8 of 38), and there they hurt 4 times against 2 helps. Example:
  ag-1211, where "centred 39% (medium)" was obeyed (-0.124).
- **The Facts annotation "[bias; drives gates only]" pulls bias and control ports into the drawing.** 13 of 67
  gate-only ports land inside with either brief, against 3 of 67 without one. port_side is 0.774 vs 0.810.
- **Medium-confidence pairs "level and mirrored" are over-applied:** 77% drawn against 64% in the official drawings.
  The rail-like line (agreement with the official drawing 0.57 vs 0.71) and mirror one-row (0.79 vs 0.88) also hurt.
- **A leftover one-row-per-stack-level pull remains** without the level line. Same-level devices share a row 0.566
  with brief2, 0.509 with nobrief, 0.406 in the official drawings. Per pair this extra pull predicts the row_ari loss
  (Spearman -0.46, p 0.015) and the DF-X loss (-0.44, p 0.019). ag-972 (-0.103) shows the staggered stacks of v1
  again; the cascode-column lines are the likely driver.
- **One misrecognition happened to score:** in ct-013 the brief lists Vcont, the varactor control input, as an
  output. The pair still gains +0.087, because the official drawing touches both sides with Vcont and draws it as a
  label, so DF-X hides the error.

**(b) Ignored: small, and mostly not a lost opportunity.**
- 38 of 514 claims (7.4%) are followed by the official drawing but by neither draft. Most are mirror-image
  orientation (12), cascode column (5), tail centred (4) and feedback outside (4).
- New held-out measure for this verdict (table below): on the 90 dev_confirm90 LLM-direct drafts, the official
  drawing follows a claim the draft breaks in only 38% of cases (141 of 371). On the 60 pairs outside the probe it is
  34% (62 of 183).
- Even for statements rated 0.85 or more, the official drawing follows only 67-68% of the claims the draft breaks
  (32 of 48; other 60 pairs: 13 of 19).
- So Claude departs from a convention mostly where designers depart too. A prompt statement or check that pushes
  every departure back is wrong about as often as it is right.
- The exceptions are the mirror images, which the existing arrangement checks (mirror_same_side; 8/8 and 8/8
  aligned flags right on dev90) and the mechanical B' already deliver, and two rare kinds: converter inductor
  horizontal (6/6) and stage bridge (4/4).

**Not a cost problem.**
- Brief v2 adds +1,425 input tokens per draft (+9.2%) and about +$0.015 per pair.
- It does not lengthen thinking (draft output -281 tokens, n.s.) and does not add repairs (7 pairs per arm).
- The table's 268 s vs 171 s comes from three 900 s CLI timeouts in the brief2 arm (ag-2455 twice, ag-2460 once).
  The harness classed them as infrastructure failures, and they happened under about 2.5 times the concurrent
  EEschematic load. Without them the difference is +6.8 s [-17, +30].

**The measured nobrief arm was not a clean "no brief" request.** It keeps:
- 148 hint lines that cite undefined S-ids (9.7% of hint lines);
- two house-rule mentions of "the brief" (house_rules.md line 3, and H3.1 at line 42);
- a context note that promises "an analysis of the circuit".

A clean removal also needs those fixed.

### Held-out conditional precision of brief-v2 claims as would-be checks

The drafts are LLM-direct, with no brief, hints or exemplars (code 70299bc6), on dev_confirm90. The script
cond_precision_dev90.py uses the claim code of the first diagnosis. For each kind the table gives the claims the
draft breaks and how many of those the official drawing follows (= the precision of a check that fires on every
break).

| kind @ qualifier | dev90: breaks / official follows | other 60 pairs | existing aligned flags (dev90): right / flagged |
|---|---|---|---|
| converter inductor horizontal | 6 / 6 (1.00) | 3 / 3 | 0 / 0 (no check) |
| stage bridge (cap) | 4 / 4 (1.00) | 1 / 1 | 1 / 1 |
| mirror mirrored, medium, one output | 15 / 12 (0.80) | 5 / 4 | 8 / 8 |
| mirror_load mirrored, high | 21 / 16 (0.76) | 6 / 5 | 8 / 8 (unflagged breaks: official follows 8 of 13) |
| mirror mirrored, high, several outputs | 8 / 6 (0.75) | 4 / 3 | 3 / 3 |
| diff pair level+mirrored, medium | 21 / 12 (0.57) | 7 / 5 | 10 / 15 |
| cascode same column, low | 18 / 10 (0.56) | 10 / 6 | 0 / 0 |
| tail centred, high (dev rate 85%) | 24 / 11 (0.46) | 5 / 0 | 0 / 1 |
| signal path step (names) | 19 / 7 (0.37) | 14 / 5 | 2 / 4 |
| cascode same column, medium | 20 / 6 (0.30) | 8 / 3 | 0 / 0 |
| io side out / in | 30 / 9, 50 / 9 (0.30, 0.18) | 21 / 4, 28 / 8 | 0 / 0 |
| feedback outside | 30 / 7 (0.23) | 19 / 4 | 0 / 0 |
| bias branch outside, medium | 11 / 1 (0.09) | 8 / 1 | 1 / 2 |
| tail centred, medium (39%) | 11 / 0 (0.00) | 5 / 0 | 0 / 0 |
| **all** | **371 / 141 (0.38)** | **183 / 62 (0.34)** | **43 / 61 (0.70); other 60 pairs 16 / 24** |

- The probe30 drafts of this run agree. Where the nobrief draft breaks a claim, the official drawing follows it in
  62 of 177 cases (0.35), and the existing aligned flags are right in 20 of 29.
- The probe's "helped" kinds do not hold up out of sample as checks: tail centred (high) is 0 of 5 on the other 60
  pairs.

## Options

All three start from the same clean-up. Remove the dangling references:
- hint rationales name devices instead of S-ids (brief._rel_why, e.g. "tail XM5 of diff pair XM1/XM2");
- H3.1 and line 3 of house_rules.md no longer cite the brief;
- the DRAFT_CONTEXT_NOTE lists only the sections present, which also fixes the slot-grid promise in the 10 requests
  per arm that have no exemplar section.

### Option A (recommended): no brief text in the draft request; the analysis acts only where it is checked

**Change:**
- Drop the brief section from the draft request by default. Keep the version 1 and 2 briefs reproducible under a knob
  (e.g. `-brief2`, `-briefv1`) as exploration arms only.
- Keep the analysis (brief_data, structures, recognize) as the single internal source for:
  - the hint rationales;
  - the arrangement checks (mirror_same_side, prior_conflict);
  - the B' mirror post-pass;
  - the selection's arrangement term.
  Each of these has its own ablation (-noprior, -nocheck, -nomirror).
- Add new check codes only where the held-out conditional precision is at least 0.75, which means only converter
  inductor horizontal and stage bridge. They are rare (6 and 4 departures in 90 pairs), so they are optional. Tail
  centred, cascode column, feedback outside, port sides and signal-path direction must not become checks; they fail
  the precision gate.

**Expected mechanism:**
- DF-X stays at the nobrief level (≈ brief2, within noise).
- port_side returns to the nobrief level (0.810 vs 0.774; the "drives gates only" annotation is gone).
- The level-row pull returns to about 0.51, and the over-applied medium-pair and low-rate statements disappear.
- The brief's real but narrow help is mostly mirror images in complex LDO-type circuits (ag-2455, ag-2456, ag-2580).
  In the full method it is carried by mirror_same_side in the look -> fix, by B' and by the selection term, which act
  on the drawn version and only where it departs.
- One analysis, one channel per use, no free-floating prose. That is the tight linkage the rule asks for.

**Offline test (no model calls):**
1. Rebuild every draft request for dev_confirm90 with the clean-up. Assert:
   - no "S<n>" token outside an exemplar grid;
   - no "brief" in the house rules;
   - the context note matches the sections present;
   - the hint lines are otherwise byte-equal to the 594528a4 hints (only the rationale tags changed).
2. If the two new codes are added: their conditional precision on the 60 non-probe dev_confirm90 LLM-direct drafts
   (gate ≥ 0.75), their firing rate on the 90 official drawings (gate ≤ 10% of eligible instances), and the R3-style
   counterfactual (apply the suggested op on the draft, rescore DF-X; gate: not negative).

**Minimal live check (dev_probe30):**
- One arm, `draft_only` at the new commit (no brief, clean references): 30 drafts, about $16 notional.
- Compare against the 594528a4 `draft_only` and `draft_only-nobrief` arms with `--allow-cross-version`, named in the
  table: only the request text changed.
- Pre-stated pass criteria:
  - mean DF-X no more than 0.02 below the brief2 arm (the probe cannot resolve less);
  - port_side ≥ 0.79;
  - gate-only ports drawn inside ≤ 5 of 67;
  - same-level row share ≤ 0.53.
- Then record in EXPERIMENT_PROTOCOL "Components of the method" before the dev_confirm90 run (task #51): "brief: out
  of the draft request". The hints become the only prompt-side carrier of structure, so `draft_only-noprior` must be
  in #51 to give them their own ablation.

### Option B: brief v3, restricted to the statement kinds that helped

**Change:** a short structure list in the draft request.
- Kept: high-confidence tails (rail side and centred), diff pairs (high only), mirror loads in one row and as mirror
  images, and stage bridges, with device names. Converter inductor is added only if it is retained.
- Dropped: rates, statistic lines, evidence text, the preamble, the port annotations, the rail-like line, every
  medium or low structure, cascode columns, feedback, signal paths and hypotheses. Roughly 300-600 tokens.

**Expected mechanism:**
- Keeps the probe's helped pushes and drops most hurt ones. In-sample on the probe these kinds net +7 of 124
  instances (11 helped, 1 hurt, 3 lost; 5 of the 11 in ag-2455); the rest of v2 nets -5.
- Out of sample, though, tail centred is right 0 of 5 times where Claude departs. The surviving content is mirror
  images, which B' and the checks already deliver.
- The expected DF-X effect is ≤ +0.005, below what probe30 (CI ±0.023) or dev_confirm90 with one draft can detect.

**Offline test:**
- Rebuild v3 for probe30 and dev_confirm90 and count statements and characters.
- Recompute helped, hurt and lost restricted to the v3 kinds on the three existing probe arms. This is an in-sample
  ceiling.
- Compute the held-out conditional precision of each v3 kind on the other 60 pairs. Drop any kind below 0.75, which
  already removes tail centred.

**Live check:** `draft_only-briefv3` against the new no-brief `draft_only`, both at one commit on probe30 (60 drafts
if A's arm is shared).
- The pass test of the component rule is a positive lower CI on dev_confirm90. That needs about 2 drafts × 90 pairs
  per arm to have any power.
- Not recommended unless the offline numbers surprise. The prior expectation is "unchanged", and the rule then
  removes it again.

### Option C: merge the brief's structure facts into the hint lines (each fact once)

**Change:**
- No brief section.
- The hint vocabulary gains the relations pairwise hints cannot express: "XM3/XM4 mirror images (mirror load)",
  "Cm2 within 1.5 pitches of XMD1 (stage bridge)", "L1 horizontal (converter inductor)", and possibly "XM5 centred
  under XM1/XM2".
- These are emitted under the hints' own gate (confidence ≥ 0.85, the header's "95%") with device names, never
  S-ids.

**Expected mechanism:**
- One confidence semantics, no restated house-rule statistics, no conflicting second channel.
- The open question is the exemplar grid, which contradicts 13.8% of brief implications (17% on complex circuits);
  the hints would inherit that.
- It is still prompt text, which is what failed: hints already restate 36.5% of the brief's expressible implications,
  and Claude breaks only 9.6% of confident relations.

**Offline test:**
- For each new relation kind, measure unconditional precision on the dev_confirm90 official drawings (gate ≥ 0.95,
  to keep the header true) and conditional precision on the LLM-direct drafts (gate ≥ 0.75).
- Measure conflicts with the transferred grid.
- Expect only the mirror-image, stage-bridge and converter lines to pass.

**Live check:** `draft_only` with merged hints against the new no-brief `draft_only` on probe30 (shared base arm).
- The hints component itself was neutral live (-noprior -0.003 [-0.031, +0.026] at b0577d19) and has not been
  ablated since its pruning, so C grows a component that has not shown it is useful.
- Do it only after #51 shows the hints pass `-noprior`.

## Recommendation: Option A

Why:
- It is the only option consistent with the component rule on the evidence in hand. v1 hurt (removal +0.034 at
  b0577d19; +0.016 at 594528a4), v2 is "unchanged", and the claim-level and held-out analyses explain why: redundant,
  rates misread, and departures mostly shared by designers.
- What the brief does that is useful and reliable (mirror images) is already delivered, by components that act on the
  drawn version and have their own ablations.
- It is also the cheapest step: a text clean-up and one 30-draft live check. B and C both start from it.

Risks:
1. **Rare real help in complex LDO-type circuits is lost from the draft.** ag-2455 (+0.092) followed three v2-only
   lines (stage bridge, medium pair mirrored, mirror-load images).
   - Mirror images return through the checks, B' and selection in llm_draft_loop. The stage bridge returns only if
     its check is added.
   - draft_only alone (an internal checkpoint) will not get them back.
   - This costs at most the +2 net instances of 514 measured.
2. **label_f1:** brief2 was +0.062 over nobrief (+0.006 DF-X).
   - The second diagnosis attributes it to single-sample changes plus the coincidental ct-013 Vcont. If part of it is
     real (port classes, name pairs), A gives it up.
   - Watch label_f1 and auto-net false positives in the live check; brief2 had 27 against 18.
3. **Power:** the decision rests on "no detectable effect" (one draft per pair, CI ±0.023), backed by mechanism.
   - A hidden effect of +0.01 to +0.02 cannot be excluded on probe30.
   - The claim-level net (+2 of 514) and the held-out precision (0.34) make a large one unlikely.
4. **Requests change for every arm** (house-rule and hint-rationale text).
   - The old caches will not replay, and comparisons must be re-run at one commit. #51 already plans this, so make the
     change before #51, not after.
5. **Delivery through the look -> fix is unproven live.** Before R3 the loop resolved 4 of 93 mirror findings it was
   not shown.
   - If Claude does not act on findings, the mirror help comes only from B' and the selection term (R3: +0.0098
     in-sample on the pilot; +0.0020, n.s., on the 60 pairs outside the calibration).
   - This is a risk for the checks' own ablation (-nocheck in #51), not for removing the brief.
6. **Scope:** this covers the brief section of the draft request.
   - The brief tool of the agent/MCP workflow is untouched. If an agent arm is in the method, it needs its own
     ablation under the same rule.
   - The paper must not claim the brief as a method component; "structure recognition" stays, credited through the
     checks, B' and the hints.

Scratch evidence for this verdict (new): cond_precision_dev90.py, cond_precision_dev90.json and
cond_precision_dev90.txt in this directory. The rest is from the three diagnoses' scratch files (claims_rows.json,
perpair.json, anatomy.json, overlap.json, report.txt).
