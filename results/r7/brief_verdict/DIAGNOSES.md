# Diagnoses (three lenses: claim adherence, per-pair mechanisms, cost and request anatomy)

## Verdict: almost everything the v2 brief says about the drawing, the model alread

Verdict: almost everything the v2 brief says about the drawing, the model already does without it. Removing it would not change agreement with the official drawings, so the brief as prompt text fails the project's component rule and should be redesigned or removed.

Sanity checks (all computed):
- The rebuilt brief2 text equals the brief section of the saved draft_only request in 30/30 pairs. The rebuilt v1 text equals the briefv1 request in 30/30. 0/30 nobrief requests contain a brief.
- In every arm, final/drawing.json equals v{scored_version} in 30/30 pairs.

What was counted:
- 514 claim instances in 28 pairs (ar-6206 and lt_RC_lowpass_step_response have none). 12 io_side instances were dropped because a drawing has no port label for the net.
- The claims are the briefclaims kinds the v2 text states (with its caps of 40 structures, 4 signal paths and 4 feedback lines; no structure was hidden), plus the R8 statements and the inputs/outputs line.
- R8 statements: mirror and mirror_load "as mirror images" per output (only qualifiers rated at least 0.70), common-gate pairs, stage bridges, converter inductor horizontal.
- Signal paths are split into unique steps.
- The 34 kept function hypotheses are not drawing claims. They match the benchmark type in 29/34.

Results:
- **Redundant claims:** 319/514 (62%) are followed by both the brief2 and the nobrief draft. Of the 359 instances brief2 follows, 88.9% are also followed without any brief.
- **Share followed with no brief:** the nobrief draft follows 65.6% (official 70.2%, brief2 69.8%, briefv1 draft 68.1%). Of the claims the official drawing follows, nobrief follows 82.8% and brief2 86.1%.
- **Following goes up, matching the official drawing does not:** brief2 minus nobrief follow rate is +0.043 [-0.002, +0.086] (pair-cluster bootstrap). Agreement with the official drawing is +0.004 [-0.032, +0.043]. Helped 24 and hurt 16, and the brief2 draft lost 12 instances the nobrief draft got right (and avoided 6 it got wrong): +2 instances out of 514.
- **The helped instances are concentrated:** 9 pairs, 22/24 in complex circuits, 9 in ag-2455 alone. They are tails centred, medium-confidence diff pairs, mirror images and stage bridges in LDOs.
- **The stated rates do not steer the model:** the brief raises following by +12 of 241 claims rated at least 0.80, and by +4 of 38 claims whose stated rate is below 0.50 (where the text itself says designers rarely draw it that way). Those under-0.50 claims give hurt 4 vs helped 2.
- **The R8 additions add almost nothing beyond v1:** on R8 claims the briefv1 draft follows 0.67 vs brief2 0.68. Where brief2 follows and v1 does not and the official does: 8 instances; the reverse: 7.
- **Ignored claims:** 38 (7.4%) are followed by the official drawing but by neither draft:
  - 12 mirror-image statements (mirror_mirrored 7, mirror_load_mirrored 5)
  - cascode 5, tail_centred 4, feedback 4 (rated 39%)
  - io_side 3, converter inductor 2, signal path 2, diff pair 2, tail 2, mirror one-row 1, mirror_load one-row 1
  
  The model ignores these with or without the brief.
- **Would the loop's arrangement checks already catch the ignored claims?** Partly. With the hold-out prior, mode draft, they flag 11/38 with a matching suggested change (9 gate-side mirror findings, 2 prior conflicts), the same 11 on the brief2 and nobrief drafts. They flag none of the ignored cascode, tail-centred, inductor, port-side or signal-path claims; those have no corresponding check.
- **The checks would also deliver part of the brief's help:** they flag 9/24 helped claims on the nobrief draft. They also flag 3/16 hurt claims there, so on those they would push toward the wrong drawing. Of their flags, the official drawing follows the claim in 12/19 (brief2 draft) and 20/29 (nobrief draft).
- **The row pull of v1 is halved, not gone:** with the stack-level line dropped, the brief2 draft still puts devices of one stack level in one row 0.566 of the time (1984 device pairs), against nobrief 0.509, official 0.406 and briefv1 0.613. Per pair this extra pull predicts the loss in row_ari (Spearman -0.46, p 0.015) and in DF-X (-0.44, p 0.019). It matches the table's row_ari of 0.513 (brief2) vs 0.563 (nobrief).

Conclusion: what the brief text adds beyond the model's own reading of the netlist is about 24 correct pushes, cancelled by 16 wrong pushes and 12 losses, and a leftover pull toward one-row stack levels. The arrangement checks already cover part of both what it ignores and what it helps.

A redesign would:
- turn the useful structure statements (tail centred and on the rail side, medium-confidence pairs level and mirrored, mirror images, cascode column, stage bridge beside its stage) into checks on the draft in the look-then-fix loop, where they act as feedback on what was actually drawn;
- extend the arrangement checks to the uncovered kinds;
- drop the statements rated below 0.5;
- stop restating the ones the model already follows.

**Claim instances by kind** (n=514, 28 pairs). R = redundant, H = helped, Hu = hurt, I = ignored, O = other. The O split is: nobrief follows and official follows / nobrief follows and official does not / no drawing follows. Follow rates and agreement with the official drawing are shares.

| kind | n | R | H | Hu | I | O | follow official / brief2 / nobrief / briefv1 | agree with official: brief2 / nobrief / briefv1 |
|---|---|---|---|---|---|---|---|---|
| ALL | 514 | 319 | 24 | 16 | 38 | 117 (12/6/99) | .70/.70/.66/.68 | .81/.81/.81 |
| cascode | 69 | 42 | 3 | 1 | 5 | 18 | .57/.67/.62/.71 | .75/.71/.74 |
| io_side (ext.) | 64 | 30 | 1 | 2 | 3 | 28 | .56/.52/.53/.56 | .83/.91/.88 |
| signal_path step | 53 | 41 | 1 | 1 | 2 | 8 | .81/.81/.79/.79 | .92/.91/.87 |
| tail | 38 | 31 | 2 | 0 | 2 | 3 | .84/.87/.82/.76 | .87/.82/.87 |
| tail_centred | 38 | 16 | 3 | 1 | 4 | 14 | .55/.53/.42/.39 | .82/.76/.74 |
| mirror one_row | 33 | 29 | 0 | 1 | 1 | 2 | .88/.91/.94/.88 | .79/.88/.88 |
| bias_branch | 32 | 23 | 0 | 0 | 0 | 9 | .69/.72/.72/.69 | .97/.97/1.0 |
| mirror_mirrored (R8) | 31 | 17 | 1 | 2 | 7 | 4 | .81/.65/.58/.71 | .65/.71/.71 |
| diff_pair | 28 | 17 | 3 | 3 | 2 | 3 | .71/.82/.68/.68 | .75/.68/.82 |
| mirror_load_mirrored (R8) | 28 | 13 | 4 | 1 | 5 | 5 | .82/.64/.50/.64 | .75/.68/.75 |
| mirror_load | 22 | 20 | 0 | 0 | 1 | 1 | 1.0/.91/.95/.91 | .91/.95/.91 |
| feedback | 18 | 5 | 1 | 0 | 4 | 8 | .44/.33/.28/.33 | .67/.61/.67 |
| common_gate_pair (R8) | 14 | 9 | 1 | 1 | 0 | 3 | .79/.79/.79/.71 | .86/.86/.79 |
| stage_bridge (R8) | 9 | 5 | 3 | 0 | 0 | 1 | .89/.89/.67/.67 | .78/.56/.56 |
| mirror_ref_end | 8 | 2 | 0 | 1 | 0 | 5 | .12/.38/.25/.25 | .75/.88/.88 |
| rail_like | 7 | 0 | 1 | 2 | 0 | 4 | .29/.43/.29/.29 | .57/.71/.43 |

Further kinds: load 6, stack 5, inverter 4 and cross_coupled 3 are all redundant. converter_inductor 3 (R 1, I 2). source_coupled_group 1 (R).

**By confidence (selected):**

| kind @ confidence | n | R | H | Hu | I |
|---|---|---|---|---|---|
| diff_pair@medium | 22 | 11 | 3 | 3 | 2 |
| diff_pair@high | 5 | 5 | 0 | 0 | 0 |
| tail_centred@high | 30 | 15 | 3 | 0 | 4 |
| tail_centred@medium (stated 39%) | 8 | 1 | 0 | 1 | 0 |
| cascode@medium | 48 | 35 | 2 | 0 | 2 |
| cascode@low | 13 | 3 | 1 | 1 | 3 |
| mirror_mirrored@high | 13 | 6 | 0 | 1 | 4 |
| mirror_mirrored@medium | 18 | 11 | 1 | 1 | 3 |

**By the dev rate the v2 text states** (brief2 / nobrief / official follow counts):

| stated rate | n | brief2 follows | nobrief follows | official follows | H | Hu |
|---|---|---|---|---|---|---|
| ≥0.80 | 241 | 190 | 178 | 203 | 13 | 5 |
| 0.70–0.80 | 82 | 61 | 58 | 59 | 4 | 4 |
| 0.50–0.70 | 88 | 62 | 58 | 51 | 4 | 1 |
| <0.50 | 38 | 12 | 8 | 11 | 2 | 4 |
| no rate | 65 | 34 | 35 | 37 | 1 | 2 |

**By tier:**

| tier | n | H | Hu | I | follow brief2 / nobrief | agree brief2 / nobrief |
|---|---|---|---|---|---|---|
| complex | 317 | 22 | 13 | 28 | .70 / .63 | .75 / .74 |
| medium | 141 | 2 | 3 | 6 | .72 / .69 | .89 / .91 |
| simple | 56 | 0 | 0 | 4 | .66 / .71 | .91 / .89 |

**Paired, pair-cluster bootstrap** (2000 resamples, seed 0):

| comparison | follow | agree with official |
|---|---|---|
| brief2 − nobrief | +0.043 [-0.002, +0.086] | +0.004 [-0.032, +0.043] |
| briefv1 − nobrief | +0.019 [-0.006, +0.047] | +0.004 [-0.031, +0.038] |
| brief2 − briefv1 | +0.023 [-0.023, +0.068] | +0.000 [-0.038, +0.039] |

- Per pair, the claim-agreement difference against the DF-X difference: Spearman 0.295 (p 0.127, n=28).
- Helped instances by pair: ag-2455 9, ag-2456 4, ag-2580 3, ag-2484 2, i2n-1347 2, and 1 each in ag-1324, ag-2460, ar-2393, ct-013.

**Arrangement checks** (mode draft, hold-out prior; "aligned" = the finding names the claim's devices and asks for the change the claim implies):

| what | flagged with aligned change |
|---|---|
| ignored, flagged on brief2 draft | 11/38 (9 mirror findings, 2 prior conflicts) |
| ignored, flagged on nobrief draft | the same 11/38 |
| ignored: mirror_mirrored | 5/7 |
| ignored: mirror_load_mirrored | 2/5 |
| ignored: diff_pair | 2/2 |
| ignored: tail | 1/2 |
| ignored: feedback | 1/4 |
| ignored: cascode, tail_centred, converter, io_side, signal_path, mirror one-row, mirror_load one-row | 0 |
| helped, flagged on nobrief draft | 9/24 |
| hurt, flagged on nobrief draft | 3/16 |
| all broken claims, brief2 draft | 19/155 |
| all broken claims, nobrief draft | 29/177 |
| flags where the official drawing follows the claim | 12/19 (brief2), 20/29 (nobrief) |

**Statements dropped in v2** (follow k/n: official / brief2 / nobrief / briefv1):

| statement | official | brief2 | nobrief | briefv1 |
|---|---|---|---|---|
| levels same_row | .406 | .566 | .509 | .613 (n=1984) |
| levels_order | .729 | .807 | .765 | .846 (n=4517) |
| branch | .511 | .539 | .550 | .583 |
| high_fanout | .388 | .500 | .474 | .480 |
| port_dir | .471 | .353 | .353 | .500 |
| bias_line | 0 | .286 | .143 | .357 |

Per pair, the level-row pull of brief2 over nobrief (mean +0.062; 11 pairs higher, 8 lower) against the row_ari difference: Spearman -0.457 (p 0.015); against the DF-X difference: -0.440 (p 0.019).

Mechanisms:
- Redundancy: 88.9% of the brief-v2 claims the brief2 draft follows are also followed by the nobrief draft (319/359). Without any brief the model follows 65.6% of the claims, and 82.8% of those the official drawing follows.
- The brief raises how often the model follows the claims (+4.3 points) but not how often it matches the official drawing (+0.4 points, n.s.). It follows statements wrongly as often as rightly: 24 helped, 16 hurt, 12 lost that the nobrief draft got right, 6 wrong ones avoided.
- The stated rates do not modulate adherence. Statements the text itself rates below 50% are followed more with the brief (12 vs 8 of 38), giving hurt 4 vs helped 2 there. The rate wording is read as an instruction, not as uncertainty.
- The useful unique content is narrow: tail centred and on the rail side, medium-confidence diff pairs level and mirrored, mirror images, and stage bridges, in complex LDO circuits (ag-2455, ag-2456, ag-2580). 22 of the 24 helped instances are in complex circuits.
- The R8 statements add almost nothing over the v1 brief, which named the same structures without them: on R8 claims the v1 draft follows 0.67 vs brief2 0.68 (8 vs 7 discordant correct instances).
- A pull toward one row per stack level remains after the level line was dropped: same-level devices share a row 0.566 with brief2 vs 0.509 without (official 0.406). Per pair this pull predicts the row_ari and DF-X losses (Spearman -0.46 and -0.44, both p < 0.02).
- Ignored claims (7.4%) are mostly mirror-image orientation (12), cascode column (5), tail centred (4) and feedback outside (4). The arrangement checks catch 11 of 38 (gate-side mirror findings, 2 prior conflicts). The tail-centred, cascode-column, inductor, port-side and signal-path claims have no corresponding check.
- The arrangement checks already reproduce 9/24 of the brief's helped instances as feedback on the nobrief draft. That supports moving the brief's structure claims into reference-free checks inside the look-then-fix loop instead of prompt text.

## Per-pair check of brief v2 against no brief (dev_probe30, code 594528a4, one liv

Per-pair check of brief v2 against no brief (dev_probe30, code 594528a4, one live draft per pair and arm, brief v1 used as a third sample). Every number below was computed from the records, the saved drawings, the rebuilt briefs and the official reference IRs. The rebuilt briefs match the saved requests on 30/30 pairs for both versions, and the brief section is the only difference between the arms' draft requests on all 30 pairs.

**Main result: brief v2's +0.003 DF-X is not explained by its statements.**
- The two largest gains (ar-6206 +0.199, amsnet-607 +0.103) are pairs where the v2 brief recognises no structure. For ar-6206 it says only ports and rails ('none recognised', 'inputs: -'); for amsnet-607 it gives one signal path that all three drafts follow.
- Without these two pairs, brief2 minus nobrief is -0.008. On the 24 pairs whose brief states at least one structure it is -0.006 (11 wins, 12 losses).
- Measured instance by instance, the v2 statements are followed in line with the official drawing only slightly more often with the brief: 0.817 brief2, 0.812 briefv1, 0.802 nobrief (453 instances).
- Sampling noise is large. Similarity between two drafts of the same pair is 0.75-0.80 DF-X. The two brief drafts are a little closer to each other (0.797) than either is to the nobrief draft (0.766 and 0.751). On 27 non-identical pairs the closest two samples are brief2/briefv1 in 14, brief2/nobrief in 9 and briefv1/nobrief in 4.

**Six largest gains:**
- **ar-6206 (+0.199):** brief2 and briefv1 drew the same arrangement (R2 horizontal at the bottom, Is far left, M1 gate left). The nobrief draft put R2 vertical between M1 and M2, Is under M1, and flipped M1. The v2 brief has no content that could cause this, so it is sampling noise.
- **amsnet-607 (+0.103):** all three drafts differ. Only brief2 drew R2 horizontal like the official drawing. The only v2 statement is the signal path, which every draft follows, so this is noise.
- **ag-2455 (+0.092):** brief2 alone split the XMD error amplifier into a second lower band, as the official drawing does. briefv1 and nobrief agree with each other: both put the XMD devices into the long rows (same-level devices in one row: brief2 0.46, briefv1 0.70, nobrief 0.73, official 0.35). brief2 also followed three v2-only lines that the other drafts did not:
  - "stage bridge: cap Cm2 joins the gate and the drain of XMD1 ... (drawn: within 1.5 device pitches ... 96%)"
  - "diff_pair: halves level and mirrored 75% (medium)" for XMD4/XMD3
  - "mirror_load ... reference and output as mirror images 84%" for XMD7/XMD5

  It drew VIN in pieces, the 25% option of the rail-like line, which here matches the official drawing. This is a plausible v2 effect, from one sample.
- **ct-013 (+0.087):** the geometry of briefv1 and nobrief is identical. brief2 swapped the tank order (tau_x -0.31). The whole gain is Vcont: both brief drafts drew it as an output pin on the right plus a label, while nobrief wired it along the bottom (label_f1 +0.67, port_side +0.33). The cause is plausibly v2's "outputs: Vcont (by topology (declared ports with a driving pin))" (v1: "port Vcont is probably an output"). That is a misrecognition, since Vcont is the varactor control input; it scores only because the official Vcont touches both the left and right sides and is drawn as a label.
- **ag-1758 (+0.072):** brief2 alone has the official PMOS order M3 M1 M2 M4 (tau_x 0.97 against 0.62); briefv1 and nobrief agree on M3 M1 M4 M2. brief2 also labelled VG, Z and VSS exactly as the official drawing does. No v2 statement separates the drafts: the bias_branch lines are followed by all three. v1 listed Z as a high fan-out net, yet briefv1 did not label it. This is noise.
- **ar-2393 (+0.048):** brief2 and nobrief have the same rows and columns (similarity 0.887). brief2 mirrored the MC/MR neighbours, with MC2 facing MC3 as in the official drawing (orient_inv 0.50 against 0.39, pair_recall 0.80 against 0.40). The plausible cause is "S1 diff_pair XMR3,XMC3 [medium]" together with "- diff_pair: halves level and mirrored 75% (medium)". briefv1 had the same structure line without the rate and did not mirror. Part of the gain is lost on port_side, because VBIAS5 went to the top and VREFCM inside.

**Six largest losses:**
- **ag-1211 (-0.124):** all three drafts differ. brief2 and briefv1 followed "S3 tail XM5 (tail of S1) [medium]" with "centred on the pair's axis 39% (medium)" and centred XM5 above XM17/XM19. The official drawing keeps XM5 with the power switches, and nobrief did not centre it, so a stated 39% was still obeyed. brief2 also put VCONT2 and VIN at the top and VCONT4 inside (port_side 0.67 against 1.00). v1's 'probably an input' hypothesis, which briefv1 followed to the left edge, is gone in v2. The v2 line "switching converter ... drawn with the inductor lying horizontal in 92%" was ignored: L1 is vertical in all three drafts.
- **ag-972 (-0.103):** brief2 and briefv1 drew the same staggered columns, M5-M3-M1 and M6-M4-M2 one row lower, so M3 sits level with M6 and M1 with M4 (row_ari -0.15). nobrief and the official drawing put M3/M4 and M1/M2 in rows (row_ari 1.00). This reproduces the failure that the R5 diagnosis attributed to v1's stack-level line, but v2 has no such line. v2 does say "common-gate pairs ... XM3/XM4 (VNB2) drawn level and mirrored in 79%", and brief2 did not draw them level while nobrief did, so that statement was ignored. The cascode column lines are the only plausible driver. Splitting VNB2 into two pins gained label_f1 +0.30.
- **ag-1474 (-0.079):** the arrangement is the same in all three. Only the neighbour that faces the mirror reference XM19 differs: the brief drafts chose XM21, nobrief chose XM16 (the official pair), so pair_recall is 0.5 against 1.0. The structure line lists "out XM21, XM16" with XM21 first. A weak link, probably noise.
- **ag-2533 (-0.079):** brief2 and briefv1 put the input pairs and all NMOS sinks in one row, with the tails centred below. nobrief and the official drawing use three bands. Same-level devices in one row: official 0.75, brief2 1.00, briefv1 1.00, nobrief 0.75; row_ari 0.57 against 0.95. VIN was drawn in pieces against the official wire, following the 25% option of the rail-like line, and VREF was placed inside.
- **ar-510 (-0.053):** all three drafts drew Vs2 on top. brief2's rows (input and feedback resistors in line with their rails) are visually the closest to the official picture, but score row_ari -0.32. The official IR's single-linkage rows chain R1, X1 and R2 into one row, so this is a metric artefact, not a brief effect.
- **ag-2460 (-0.052):** brief2 and briefv1 moved XM18/XM17 to their own row, breaking "S6 mirror_load ref XM18 -> out XM28, XM22, XM15 [high] in one row 91%", which nobrief and the official drawing keep. brief2 also swapped the XM23/24 block (col_ari -0.26). It kept Cm2 next to XMD1 as the stage-bridge line says.

**What drives the per-term differences:**
- **label_f1 (+0.062, +0.0060 DF-X):** there is no label statement in v2 except the rail-like one. The gains are mostly single-sample changes where brief2 alone differs (ag-1758, ag-972, ag-2455, ag-2580), plus ct-013 from the misrecognised output. The rail-like VIN line does not move labels reliably. brief2 labels more auto-named internal nets: 27 wrong ones against 18 for nobrief, 13 of them in i2n-1347.
- **port_side (-0.036, -0.0047 DF-X):** gate-only bias and control ports were drawn inside the drawing in 13/67 cases with either brief, against 3/67 without one. Correct sides: brief2 34, briefv1 37, nobrief 42. The plausible cause is the Facts annotation "[bias; drives gates only]", which both versions keep as an exact fact, read through house rule H7.1 ("inside the drawing in 20%").
- **row_ari (-0.050, -0.0066 DF-X):** ag-972 alone accounts for most of it; without that pair the difference is -0.012 (11 wins / 10 ties / 9 losses). The pull to put same-level devices in one row persists without any level line: 0.566 brief2, 0.613 briefv1, 0.509 nobrief, 0.406 official, over 1,984 device pairs. Per pair, the pull still predicts the row loss (Spearman -0.46, p 0.015, n=28) and the DF-X loss (-0.44, p 0.019). So R5's attribution to the level line was incomplete.
- **col_ari (+0.051):** 0.82 of the 1.53 summed gain comes from ar-6206 and amsnet-607, the two pairs with no structure statements.
- **Crossings (0.23 vs 0.50, not a DF-X term):** brief2 has 7 crossings in total against 15 for nobrief, coming from 5 pairs.
- **Time (268 s vs 171 s per pair):** the gap is not a cost of the brief. Output tokens are equal (580,625 against 578,251). The gap comes from two brief2 pairs whose model calls failed and were retried: ag-2455 took 2,244 s and ag-2460 1,132 s. Without them the means are 166.5 s against 165.6 s; the median per-pair time ratio is 0.988.

**Statements that help:**
- the stage bridge (followed in line with the official drawing 0.78 against 0.56)
- mirror loads drawn as mirror images (0.80 against 0.67)
- high-confidence tails centred (0.60 against nobrief's 0.50; official 0.67)

**Statements that hurt or did nothing:**
- **Port annotation "drives gates only":** pushes bias ports inside the drawing.
- **Medium-confidence tail centred (39%):** still obeyed (ag-1211).
- **Medium-confidence pairs level and mirrored:** drawn that way in 77% of cases against 64% in the official drawings.
- **Rail-like line:** agrees with the official drawing 0.57 against nobrief's 0.71.
- **R8 converter line ('inductor horizontal'):** brief2 drew the inductor horizontal in 1 of 3 converter pairs, the same as nobrief.
- **R8 common-gate pairs line:** followed in 11 of 14 pairs with or without the brief.

Under the project rule, brief v2 as a whole does not pass on this probe.

Ranking, DF-X v2 brief2 - nobrief (b2/b1/nb = brief2/briefv1/nobrief):
| pair | b2 | b1 | nb | b2-nb | b1-nb | closest drafts (DF-X sim) | main term contributions (b2-nb, to DF-X) |
|---|---|---|---|---|---|---|---|
| ar-6206 | 0.769 | 0.749 | 0.569 | +0.199 | +0.179 | b2~b1 0.774 (b2~nb 0.571) | col +0.079, tau_x +0.068, orient +0.048 |
| amsnet-607 | 0.970 | 0.884 | 0.867 | +0.103 | +0.017 | all ~0.87-0.90 | col +0.037, row +0.032, orient +0.020 |
| ag-2455 | 0.548 | 0.464 | 0.457 | +0.092 | +0.007 | b1~nb 0.954 | tau_x +0.025, tau_y +0.024, label +0.022, pair +0.019 |
| ct-013 | 0.732 | 0.770 | 0.645 | +0.087 | +0.125 | b1~nb 0.917 (geometry b1=nb) | label +0.083, port +0.042, tau_x -0.038 |
| ag-1758 | 0.713 | 0.593 | 0.641 | +0.072 | -0.048 | b2~b1 0.815 | label +0.075, tau_x +0.044, pair -0.042 |
| ar-2393 | 0.761 | 0.543 | 0.713 | +0.048 | -0.169 | b2~nb 0.887 | pair +0.057, orient +0.016, port -0.036 |
| ag-1211 | 0.521 | 0.543 | 0.645 | -0.124 | -0.102 | b2~nb 0.704 (all differ) | port -0.042, tau_y -0.039, row -0.021 |
| ag-972 | 0.465 | 0.405 | 0.568 | -0.103 | -0.163 | b2~b1 0.848 | row -0.144, label +0.038, col +0.031 |
| ag-1474 | 0.629 | 0.591 | 0.708 | -0.079 | -0.117 | b2~b1 0.915 | pair -0.062, tau_y -0.018 |
| ag-2533 | 0.689 | 0.600 | 0.768 | -0.079 | -0.168 | b2~b1 0.784 | row -0.048, tau_x +0.027, port -0.021 |
| ar-510 | 0.614 | 0.637 | 0.667 | -0.053 | -0.029 | b2~b1 0.937 | row -0.053 (metric artefact) |
| ag-2460 | 0.575 | 0.533 | 0.628 | -0.052 | -0.095 | b2~nb 0.912 | col -0.032, tau_x -0.016 |

Overall b2-nb +0.0026. Without ar-6206 and amsnet-607: -0.008. Pairs with no v2 structure statement (6): mean +0.038. Pairs with at least one structure (24): -0.0063, 11 W / 12 L.

Per-term contributions to DF-X (b2-nb, b1-nb, b2-b1), means b2/b1/nb, W/T/L b2 vs nb:
| term | b2-nb | b1-nb | b2-b1 | means | W/T/L |
|---|---|---|---|---|---|
| tau_x_abs | +0.0016 | -0.0052 | +0.0068 | 0.739/0.687/0.726 | 12/8/10 |
| tau_y_pos | -0.0017 | -0.0022 | +0.0005 | 0.726/0.722/0.740 | 9/10/11 |
| row_ari | -0.0066 | -0.0053 | -0.0013 | 0.513/0.519/0.563 | 11/10/9 |
| col_ari | +0.0072 | +0.0056 | +0.0016 | 0.647/0.635/0.596 | 12/9/9 |
| orient_inv | +0.0004 | -0.0020 | +0.0023 | 0.764/0.746/0.762 | 11/13/6 |
| pair_recall | +0.0005 | +0.0007 | -0.0002 | 0.550/0.555/0.549 (n=23) | 7/12/4 |
| port_side | -0.0047 | -0.0114 | +0.0068 | 0.774/0.724/0.810 | 4/17/9 |
| label_f1 | +0.0060 | +0.0039 | +0.0021 | 0.746/0.722/0.684 (n=23) | 8/10/5 |

Raw term differences:
- row_ari mean -0.050; without ag-972 (-1.15) -0.012.
- port_side mean -0.036; without ag-2484 -0.024.
- label_f1 mean +0.062; without ct-013 +0.035.
- col_ari +0.051; ar-6206 (+0.56) and amsnet-607 (+0.26) supply 0.82 of the 1.53 sum.

Level-row pull (same-level device pairs in one row, 1,984 pairs): official 0.406, b2 0.566, b1 0.613, nb 0.509. Spearman of per-pair pull (b2-nb) against row_ari diff: -0.46 (p 0.015, n=28); against DF-X diff: -0.44 (p 0.019).

Gate-only ports (67), interior / correct side: b2 13/34, b1 13/37, nb 3/42. Bias class correct side: b2 0.41, b1 0.41, nb 0.54.

Label nets by class, TP/FP/FN (b2 | b1 | nb):
- rail: 28/11/2 | 29/11/1 | 27/9/3
- rail-like: 1/2/1 | 0/2/2 | 1/1/1
- port: 8/18/3 | 9/19/2 | 8/24/3
- named: 57/7/7 | 55/11/9 | 57/9/7
- auto: 1/27/0 | 0/19/1 | 0/18/1 (13 of b2's 27 in i2n-1347)

v2 statement agreement with the official drawing per instance (1 - |arm rate - official rate|), b2/b1/nb:
- diff_pair (28): 0.75/0.82/0.68
- tail_centred (38): 0.82/0.74/0.76
- mirror_load_mirrored (22): 0.80/0.79/0.67
- stage_bridge (9): 0.78/0.56/0.56
- cascode (69): 0.75/0.74/0.71
- mirror one-row (33): 0.79/0.88/0.88
- mirror_load one-row (22): 0.91/0.91/0.95
- rail_like (7): 0.57/0.43/0.71
- signal_path (35): 0.90/0.85/0.92
- converter inductor horizontal (3): 0.33/0.33/0.33
- common-gate pair (14): 0.86/0.79/0.86
- all (453): 0.817/0.812/0.802

Follow rates by qualifier, official/b2/b1/nb:
- medium diff pair level+mirrored (22): 0.64/0.77/0.59/0.59
- high tail centred (30): 0.67/0.60/0.43/0.50
- medium tail centred (8): 0.12/0.25/0.25/0.12

Draft-to-draft DF-X similarity (27 non-identical pairs): b2~b1 0.797, b2~nb 0.766, b1~nb 0.751. Closest pair: b2~b1 in 14, b2~nb in 9, b1~nb in 4.

Time:
- out_tokens: b2 580,625, b1 579,632, nb 578,251.
- throughput: b2 74.5 tok/s, nb 114.0 tok/s.
- ag-2455 b2: 3 calls, 2 failed and retried, 2,244 s. ag-2460 b2: 1 failed call, 1,132 s.
- mean time without those two pairs: b2 166.5 s, b1 167.0 s, nb 165.6 s. Median per-pair ratio b2/nb 0.988.

Crossings (total over 30 pairs): b2 7, b1 13, nb 15 (official mean 1.6 per pair). The b2-nb differences come from ag-1077 (2 vs 4), i2n-1347 (0 vs 2), i2n-1732 (1 vs 3), i2n-1733 (0 vs 2), ag-2484 (0 vs 1) and ar-510 (1 vs 0).

Mechanisms:
- Two largest gains have no statement to explain them: ar-6206 (+0.199) gets a v2 brief with only ports and rails ('Structures: none recognised', 'inputs: -'); amsnet-607 (+0.103) gets one signal path that all three drafts follow. Without these two pairs brief2 minus nobrief is -0.008; on the 24 pairs with at least one structure statement it is -0.006 (11 wins / 12 losses).
- ag-2455 (+0.092): only brief2 drew the XMD error amplifier as a separate band, as the official drawing does; briefv1 and nobrief agree on long rows (same-level devices in one row 0.46 vs 0.70 / 0.73, official 0.35). brief2 followed three v2-only lines: 'stage bridge: cap Cm2 joins the gate and the drain of XMD1 ... (drawn: within 1.5 device pitches ... 96%)', 'diff_pair: halves level and mirrored 75% (medium)' (XMD4/XMD3) and 'mirror_load ... reference and output as mirror images 84%' (XMD7/XMD5). Plausibly caused by v2; one sample.
- ar-2393 (+0.048): brief2 and nobrief share rows and columns; brief2 mirrored MC2 to face MC3 as in the official drawing (pair_recall 0.80 vs 0.40). Plausible cause: '- diff_pair: halves level and mirrored 75% (medium)' on 'S1 diff_pair XMR3,XMC3 [medium]'. briefv1 had the same structure line without the rate and did not mirror.
- ct-013 (+0.087): Vcont drawn as an output pin on the right plus a label in both brief drafts (label_f1 +0.67, port_side +0.33), caused by v2 'outputs: Vcont (by topology (declared ports with a driving pin))' and v1 'port Vcont is probably an output'. This is a misrecognition: Vcont is the varactor control input. It scores by coincidence. brief2 also swapped the tank order (tau_x -0.31), which is noise.
- ag-1758 (+0.072) and amsnet-607: brief2 alone differs (PMOS order, Z and VSS drawn in pieces) and no v2 statement separates the drafts. v1 listed Z as a high fan-out net, yet briefv1 did not label it.
- ag-972 (-0.103): brief2 and briefv1 drew the identical staggered columns (M3 level with M6, M1 with M4; row_ari -0.15 vs nobrief and official 1.00). This is the failure R5 attributed to v1's stack-level line, which v2 does not contain. brief2 ignored v2's 'common-gate pairs ... XM3/XM4 (VNB2) drawn level and mirrored in 79%' (brief2 0, nobrief 1). The only plausible driver is the cascode column lines ('in the column of the device it cascodes 68% (series node)').
- Level-row pull persists without any level line: same-level device pairs in one row 0.566 brief2, 0.613 briefv1, 0.509 nobrief, 0.406 official. The per-pair pull still predicts the row_ari loss (Spearman -0.46, p 0.015) and the DF-X loss (-0.44, p 0.019); ag-2533 (1.00/1.00/0.75, official 0.75) and ag-2580 show it as well. The row_ari mean drop (-0.050) is mostly ag-972; without it -0.012.
- port_side drop (-0.036): gate-only bias and control ports drawn inside the drawing in 13/67 cases with either brief, against 3/67 without. Plausible cause: the exact-fact annotation 'VREF[bias; drives gates only]', which both versions keep, read through H7.1 ('inside the drawing in 20%'). v1's dropped 'port X probably an input' hypothesis partly countered it: briefv1 put VCONT2/VCONT4 (ag-1211), VREF (ag-2455, ag-2533) and VBIAS5/VREFCM (ar-2393) on the left, where brief2 did not.
- ag-1211 (-0.124): 'S3 tail XM5 (tail of S1) [medium]' with 'centred on the pair's axis 39% (medium)' was obeyed by both brief drafts (XM5 centred above XM17/XM19; official and nobrief 0). A low stated rate does not stop the model following the line. The v2 line 'switching converter ... drawn with the inductor lying horizontal in 92%' was ignored: L1 is vertical in all three drafts, and in 2 of the 3 converter pairs in every arm.
- label_f1 gain (+0.062) is mostly single-sample changes where brief2 alone differs (ag-1758 Z/VSS, ag-972 VNB2 split because brief2 did NOT draw XM3/XM4 level, ag-2455 VIN, ag-2580 n3), plus ct-013 from the misrecognised output. The only label statement, rail-like 'drawn in pieces ... in 25% ..., otherwise as a wire', is followed inconsistently (VIN in pieces: brief2 3/7, nobrief 2/7; agreement with the official drawing 0.57 vs 0.71); it is wrong in ag-2533 and ag-1324 and right in ag-2455. brief2 labels more auto-named internal nets (27 wrong vs 18; i2n-1347 alone 13; i2n-1733 n4/n11 in both brief drafts).
- ag-2460 (-0.052) and ag-1474 (-0.079): the brief drafts break or choose differently from the structures their brief lists (S6 mirror load XM18 'in one row 91%' broken by brief2 and briefv1, kept by nobrief and the official drawing; mirror reference XM19 paired with XM21, listed first, instead of the official XM16). Contrary to the statements or noise.
- ar-510 (-0.053) is a metric artefact: brief2's resistor rows match the official picture, but the official IR's single-linkage row clustering chains R1, X1 and R2 into one row (row_ari -0.32).
- Statement-level agreement with the official drawing barely moves (0.817 brief2, 0.812 briefv1, 0.802 nobrief over 453 instances). Helpful: stage bridge (0.78 vs 0.56), mirror load drawn as mirror images (0.80 vs 0.67), high-confidence tail centred (0.60 vs 0.50; official 0.67). Over-followed: medium-confidence pair level and mirrored (drawn 77% vs official 64%). Harmful: mirror one-row (0.79 vs 0.88), rail-like (0.57 vs 0.71). No effect: R8 common-gate pairs (11/14 followed with and without the brief) and the converter inductor line (1/3 for every arm).
- Time 268 s vs 171 s is not a brief cost: output tokens are equal, and the gap comes from failed and retried model calls in two brief2 pairs (ag-2455 2,244 s, ag-2460 1,132 s). Excluding them 166.5 s vs 165.6 s; median per-pair ratio 0.988.

## I computed the cost and request anatomy of the three arms (brief2 = draft_only, 

I computed the cost and request anatomy of the three arms (brief2 = draft_only, briefv1, nobrief) on dev_probe30 at 594528a4. Data sources: the saved draft_request.txt files, the per-call ledgers and the records. No model calls were made and only dev pairs were read. Checks: rebuilding brief v2 with n2s.studio.brief2.brief(session_of(p)) gives exactly the saved text in 30/30 pairs, and with the brief section removed the brief2 and briefv1 requests are byte-identical to the nobrief request in 30/30 pairs.

**Cost.**
- Brief v2 adds exactly 1,425 input tokens per draft on average (range 348 to 2,826; 9.2% of the draft input). By tier: simple 644, medium 1,282, complex 2,349. Brief v1 adds 2,255 tokens (13.8%).
- It does not make the model think longer. Output tokens of the first draft call differ by -281 [-2,394, +1,486] per pair (14 pairs higher, 16 lower). Complex pairs: -1,223 [-7,366, +3,819]. By contrast v1 lengthened complex drafts by +4,049 [-2,874, +11,267].
- It does not cause more repairs: 7 pairs needed a repair in each arm, and answered calls average 1.233 per pair in all three arms.
- Output speed is the same (114.0 tokens/s in both arms), so model latency follows output length.
- Notional cost is $0.553 vs $0.538 per pair (+2.8%).
- The table's 268 s vs 171 s time per pair is almost entirely three CLI timeouts of 900 s each, all in the brief2 arm: ag-2455 twice and ag-2460 once. The harness classed them as infrastructure failures, and they account for 2,701 s of the 2,906 s total difference. The same requests then succeeded on retry in 292 s and 200 s. The brief2 arm also ran under about 2.5 times more concurrent load from the separate EEschematic run (27.4 overlapping calls per draft call vs 10.4 for v1 and 11.1 for nobrief).
- Without those three calls, the arm's mean time is 177.9 s, and the paired time difference is +6.8 s [-17, +30]. The 171 s in the table is the nobrief arm's own time.
- The "calls 1.333" in the table counts the three failed calls.

**Request anatomy.**
- The house rules are a constant 8,552 characters: 37% of the mean nobrief request, and 55% for simple pairs.
- The prior hints (4,527 characters on average) are larger than the brief (3,192). The exemplar sections are present in 20 of 30 pairs.
- The instance-attribute table already lists every pin-to-net connection from the netlist.

**Overlap.** As delivered, the brief is mostly redundant with the house rules and partly with the hints and exemplars.
- **Statistics:** 82% of the brief's percentage statements repeat a convention that a house rule in the same request already states, and 44% repeat it with the identical number.
- **Drawing implications:** half of the brief's 572 device-level drawing implications are already given elsewhere in the request: as an identical hint relation, or by the transferred exemplar grid. 13.8% are contradicted elsewhere, mostly by the exemplar grid.
- **Structure identity:** 148 hint lines name a brief structure by its S-id. These cover 110 of the 248 structures the brief shows, and all 148 point to a structure containing the hinted devices.
- **Netlist facts:** every signal-path step in the brief (112 of 112) restates pin facts from the attribute table, and port names match the .subckt line in 197 of 198 cases.
- **What only the brief gives:** 36.7% of the implications. All of these apply to named devices conventions the house rules already state in general form: tail centred under its pair, mirror reference at the row end, bias leg outside, cascode in the same column, signal path left to right, feedback above or below the forward path (a convention designers follow in only 39% of cases), and mirror-image halves. The pairwise hints cannot express most of them.
- **By length:** 28% of the brief text is structure evidence restating pin connections and name cues, 21% is instructions and headings, 14% is statistic lines, and only 9% is the structure heads (type, devices, confidence).

**Links between the components are broken in the nobrief arm.**
- 148 hint lines (9.7% of hint lines) cite S-ids that the request never defines.
- The house rules mention "the brief" twice in every request.
- The engineering-context note lists "an analysis of the circuit" in all 30 nobrief requests, and lists "slot grids of official drawings of similar circuits" in the 10 requests of each arm that have no exemplar section.

**Verdict.** Brief v2 is cheap: about +9% input tokens, no longer thinking, no extra repairs, and timeouts that can't be shown to come from the brief. But as delivered it is largely redundant with the house rules (its statistics) and partly with the hints and exemplars (relations and structure names). Its unique content is a small layer: device names attached to house-rule conventions that pairwise hints cannot express, plus name pairs, port classes and function hypotheses. That matches the n.s. result (DF-X +0.003). Under the goal's rule it should be redesigned:
- Move the unique device-level statements into the hint vocabulary (mirrored, centred under, at row end, outside), or fold them into a short structure list that the hints actually reference.
- Drop the restated statistics, the evidence text and the preamble.
- Make the hints, house rules and context note consistent with whichever sections are actually present.

**A. Request characters per pair by section (means; brief2 arm; nobrief is the same without the brief)**

| tier (median devices) | system | netlist | symbols | attributes | format | house rules | note | brief v2 (v1) | hints | exemplars: transfer + other | user total brief2 / nobrief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| simple (6) | 516 | 447 | 2,313 | 822 | 1,175 | 8,552 | 384 | 1,511 (1,857) | 1,136 | 315 + 307 | 16,982 / 15,471 |
| medium (18) | 516 | 1,188 | 2,314 | 2,820 | 1,175 | 8,552 | 384 | 2,804 (4,001) | 5,042 | 285 + 213 | 24,797 / 21,993 |
| complex (36) | 516 | 2,185 | 2,228 | 6,348 | 1,175 | 8,552 | 384 | 5,260 (6,143) | 7,403 | 1,111 + 1,682 | 36,348 / 31,088 |
| all | 516 | 1,273 | 2,285 | 3,330 | 1,175 | 8,552 | 384 | 3,192 (4,000) | 4,527 | 570 + 734 | 26,043 / 22,851 |

- Exemplar sections: a transferred grid in 20/30 pairs (simple 7, medium 4, complex 9) and an "other similar" section in 15/30.
- The brief's share of the user message is 8.8% (simple), 11.2% (medium), 14.4% (complex).

**B. Exact input tokens of the first draft call** (input + cache read + cache write; brief tokens = brief arm minus nobrief, same pair)

| tier | nobrief | brief2 | brief v2 tokens: mean [min, max] | share of input | characters per token | brief v1 tokens | v1 share |
|---|---|---|---|---|---|---|---|
| simple | 8,475 | 9,119 | 644 [348, 1,035] | 7.0% | 2.35 | 955 | 9.9% |
| medium | 12,421 | 13,703 | 1,282 [693, 1,867] | 9.2% | 2.19 | 2,380 | 15.8% |
| complex | 18,348 | 20,696 | 2,349 [1,438, 2,826] | 11.3% | 2.24 | 3,430 | 15.8% |
| all | 13,081 | 14,506 | 1,425 [348, 2,826] | 9.2% | 2.24 | 2,255 | 13.8% |

**C. Cost per arm (all 30 pairs)**

| arm | calls (incl. failed) / answered | failed calls | pairs with a repair | draft output tokens: mean / median | draft latency (s) | total output tokens | model latency (s): raw / excl. timeouts | time (s): raw / excl. timeouts | $ per pair (sum) | output tokens/s |
|---|---|---|---|---|---|---|---|---|---|---|
| brief2 | 1.333 / 1.233 | 3 timeouts, 2,701 s | 7 | 16,211 / 15,938 | 143.4 | 19,354 | 259.8 / 169.7 | 268.0 / 177.9 | 0.553 (16.59) | 114.0 |
| briefv1 | 1.233 / 1.233 | 0 | 7 | 17,992 / 16,348 | 159.7 | 19,321 | 170.3 | 171.9 | 0.557 (16.70) | 113.4 |
| nobrief | 1.233 / 1.233 | 0 | 7 | 16,492 / 14,569 | 146.4 | 19,275 | 169.1 | 171.1 | 0.538 (16.13) | 114.0 |

- Draft output tokens by tier (simple / medium / complex): brief2 3,746 / 16,481 / 28,406; v1 4,079 / 16,221 / 33,677; nobrief 3,909 / 15,937 / 29,629.
- Time by tier, excluding timeouts (simple / medium / complex): brief2 41.5 / 162.7 / 329.6 s; v1 44.8 / 170.3 / 300.5 s; nobrief 49.0 / 161.1 / 303.2 s.
- Repair output tokens, summed: brief2 94,298 (complex 82,997), v1 39,864, nobrief 83,506.

**Paired differences** (mean [bootstrap 95% CI], pairs higher / lower):

| comparison | measure | all | complex |
|---|---|---|---|
| brief2 − nobrief | draft output tokens | −281 [−2,394, +1,486], 14/16 | −1,223 [−7,366, +3,819] |
| brief2 − nobrief | draft latency | −3.0 s [−24, +14] | |
| brief2 − nobrief | answered calls | +0.0 [−0.2, +0.2], 4/4 | |
| brief2 − nobrief | time, raw | +96.9 s [−8, +259] | |
| brief2 − nobrief | time, excl. timeouts | +6.8 s [−17, +30], 12/17 | |
| brief2 − nobrief | cost | +$0.02 [−0.06, +0.10] | |
| v1 − nobrief | draft output tokens | +1,501 [−1,091, +4,254] | +4,049 [−2,874, +11,267] |

- Spearman correlations: brief tokens vs change in draft output ρ = 0.13 (p = 0.48); brief tokens vs change in DF-X ρ = −0.10 (p = 0.60).
- Repair pairs, brief2: ag-1211, ag-1324 (label-only), ag-1758, ag-2533, ar-4369, i2n-1347, i2n-1733.
- Repair pairs, nobrief: ag-1077, ag-1324 (label-only), ag-1446, ag-2455, ag-2533, ar-4369, i2n-1732. Three pairs are shared with brief2.
- Timeouts: ag-2455 (two 900 s calls, then 292 s / 35,939 tokens) and ag-2460 (one 900 s call, then 200 s / 25,021 tokens).
- Concurrent EEschematic calls overlapping each draft call: brief2 27.4, v1 10.4, nobrief 11.1. EEschematic calls started in each arm's window: 498 / 161 / 173.

**D. Overlap of the brief v2 text with the rest of the same request (30 pairs)**

Percentage statements (289 in total, in 28 pairs):

| | count | share |
|---|---|---|
| Same convention stated in a house rule of the request (H1.2, H3.1, H3.3–H3.7, H4.1, H4.2, H5.2, H6.5) | 237 | 82% |
| Identical number in that rule | 126 | 43.6% |
| No house-rule counterpart (34 function hypotheses, 6 converter, 7 load, 3 stack, 2 inverter) | 52 | 18% |

- Identical every time: signal path 83% (19/19, H1.2), feedback 39% (8/8, H5.2), rail-like 25% (7/7, H6.5), stage bridge 96% (6/6, H5.2), cascode 68% / 56% (24/24, H3.6), diff pair (18/19, H3.1).
- Differs only by qualifier: tail medium 67% / 39% vs H3.3's 97% / 85% for high confidence; mirror 26–96% vs H4.1's 91% / 71% / 85%; bias leg 77% / 79% vs H4.2's 78%; common-gate 79% vs H3.7's 80% / 75%.

Device-level drawing implications (572, counted once per pair):
- Expressible as a pairwise hint: 406. Of these, 148 (36.5%) appear as an identical hint, 3 are contradicted by a hint, for 54 the hint gives another relation on the same two devices, and 201 are absent.
- Not expressible as a hint: 166 (mirroring, tail centring, reference at the row end, "outside" placements).
- Against the transferred exemplar grid (20 pairs): 238 agree, 76 contradict, 29 involve an unmatched device.
- Combined: 290 (50.7%) are given elsewhere in the request, 79 (13.8%) are contradicted elsewhere, and 210 (36.7%) appear only in the brief.
- Given elsewhere, by tier: simple 61.0%, medium 40.4%, complex 54.2%. Contradicted: 7.3% / 8.4% / 17.0%.
- Brief-only, by kind: tail centred 38, reference at row end 33, bias leg outside 32, cascode same column 25, signal path left to right 21, feedback outside 18, mirrored halves 16 (common-gate 7, diff pair 6, cross-coupled 3), others 27.
- Hint duplication by kind: tail on the rail side 41/75; mirror in one row 23/43; diff pair level 13/28; mirror load in one row 11/28; cascode vertical order 32/69 but cascode same column 0/67 (33 have only a vertical hint); signal-path steps 6/53; common-gate level 8/14; cross-coupled level 3/3; inverter PMOS over NMOS 4/4.

Structure identity:
- 148 of 1,532 hint lines (9.7%) cite a brief S-id ("tail S3 and its pair" 44, "devices of mirror S#" 44, "cascode stack S#" 33, "halves of diff pair S#" 18, "inverter S#" 5, "cross-coupled pair S#" 4).
- They cover 110 of 248 structures shown (simple 10/14, medium 41/74, complex 59/160). All 148 point to a structure containing the hinted devices; 12 call a mirror_load "mirror".
- Hint lines restating H1.4 rates: 247 "(dev 91%)" and 145 "(dev 93%)", 392 lines (25.6%).

Netlist facts:
- Signal-path steps whose two nets are that device's pins in the attribute table: 112/112.
- Brief port names on the .subckt line: 197/198 (the lt_RC deck has no .subckt).

Brief text by content (share of characters, all / simple / medium / complex):

| content | all | simple | medium | complex |
|---|---|---|---|---|
| instructions and headings | 20.8% | 43.4% | 23.7% | 12.8% |
| statistic lines (legend and "drawn" lines) | 14.2% | 11.3% | 13.5% | 15.5% |
| structure-line heads (type, devices, confidence) | 9.1% | 2.6% | 9.0% | 11.0% |
| structure-line evidence (pin and name cues) | 28.3% | 6.5% | 26.7% | 35.5% |
| ports, rails, name pairs, other facts | 10.5% | 14.9% | 10.0% | 9.5% |
| paths | 7.5% | 11.7% | 6.8% | 6.7% |
| hypotheses | 7.6% | 8.0% | 8.1% | 7.2% |

Broken links when the brief is absent:
- The nobrief context note names "an analysis of the circuit" in 30/30 requests.
- The house rules mention "the brief" twice in every request.
- 148 hint lines cite undefined S-ids in the nobrief arm.
- The note promises slot grids in the 10 requests per arm that have no exemplar section.

Mechanisms:
- Brief v2 adds exactly +1,425 input tokens per draft (9.2%; +644 / +1,282 / +2,349 for simple / medium / complex), measured as the brief arm minus the nobrief arm on byte-identical remaining text (30/30). v1 added +2,255 (13.8%).
- No longer thinking from v2: draft output tokens change by -281 [-2,394, +1,486] per pair (14 higher / 16 lower), and complex pairs by -1,223. v1 raised complex drafts by +4,049 (n.s.), so trimming the brief from v1 to v2 removed v1's tendency to lengthen complex drafts.
- No extra repairs or calls: 7 repair pairs in every arm, answered calls 1.233 in every arm, the same repair cause mix (gate diffs; one label-only pair, ag-1324, in both). Throughput is 114 tokens/s in both arms, so latency follows output length.
- The +97 s/pair time gap in the table comes from three 900 s CLI timeouts (ag-2455 twice, ag-2460 once; 2,701 of the 2,906 s difference). The harness classed them as infrastructure failures, and they happened while the separate EEschematic run put about 2.5 times more concurrent calls on the brief2 arm than on the other two arms. Excluding them the difference is +6.8 s [-17, +30]. The table's 'calls 1.333' counts these failed calls.
- The house rules dominate the request (8,552 characters, constant: 55% of a simple nobrief request). The brief's statistic lines restate them: 237/289 (82%) of the brief's percentage statements are the same convention as a house rule in the same request, 126 with the identical number (H1.2 83%, H3.6 68%/56%, H5.2 39%/96%, H6.5 25% always identical). The others are qualifier-specific variants of the same rule, which at medium confidence (e.g. tail 67%/39%) disagree with the high-confidence numbers the house rules give.
- The hints already deliver much of the brief's structure content: 148 hint lines name the brief's structures by S-id (110/248 structures), and 148/406 hint-expressible device-level implications appear verbatim as hints. The hints cannot express mirroring, centring, row-end position or 'outside', and these make up most of the brief-only content.
- The transferred exemplar grid (20/30 pairs) agrees with 238 of the brief's device-level implications and contradicts 76 (17% of complex-tier implications are contradicted by the grid or a hint). The request therefore carries conflicting placement guidance, mainly cascode columns (28 contradicted vs 14 agreeing) and tail rail side (16 vs 52).
- Brief-only content (36.7% of implications) attaches specific devices to conventions the house rules state only in general form: tail centred, reference at the row end, bias leg outside, cascode same column, signal path left to right, feedback outside (a 39% convention), mirrored halves. Plus name pairs, port classes and function hypotheses. About 63% of the brief's characters are instructions (21%), restated statistics (14%) and restated pin evidence (28%).
- Components are cross-referenced but not tightly linked: the hints cite brief S-ids and the house rules cite 'the brief', so the nobrief request carries 148 dangling S-id references, two dangling rule mentions and a context note that names a missing analysis section. The note also promises slot grids in 10/30 requests per arm that have none. Removing the brief left DF-X unchanged (+0.003 n.s.), so under the component rule brief v2 needs a redesign: move the unique device statements into the hint vocabulary (or into one structure list that hints and rules reference), and drop the restated statistics, evidence text and preamble.

