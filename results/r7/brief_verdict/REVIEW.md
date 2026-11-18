# Adversarial review of the brief-v2 verdict (offline, no model calls)


**Bottom line:** I would keep the decision: take the brief out of the draft request before #51. Most of the reasons the verdict gives for it do not survive a noise check, and its proposed live check would most likely fail by chance even if removal is harmless.

I made no model calls and no commits, and only read runs/. My scripts and outputs are in /tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/brief_verdict/review/.

### Numbers that reproduce
- **Claim classification, 10 random pairs** (seed 20261118: ag-1077, ag-1211, ag-1324, ag-1758, ag-2334, ag-2460, ag-2533, ar-3941, i2n-1347, i2n-1733).
  - I wrote my own code (rv_claims.py). It parses the brief text actually saved in each request and scores each arm's `v<scored_version>` drawing.
  - The rebuilt brief text equals the saved one on 10 of 10 pairs.
  - My 228 instances match the verdict's claims_rows.json per pair and per kind: 150 followed by both drafts, 4 helped, 8 hurt, 7 lost, 2 avoided, 17 ignored, 40 none.
  - On all 30 pairs I get the same 514 rows: 319 / 24 / 16 / 12 / 6 / 38 / 99. That gives net +2, 88.9% redundant, and the nobrief draft following 82.8% of what the official drawing follows.
- **Paired DF-X v2** (rv_dfx.txt): brief2 − nobrief = +0.0026 [−0.020, +0.026], Wilcoxon p 0.93.
  - Small error in the verdict: from brief2's side the W/T/L is 13/3/14. The verdict pairs the brief2 − nobrief mean with 14/3/13, which is the nobrief-side count.
  - briefv1 − nobrief = −0.016 [−0.048, +0.017], so the v1 harm seen at b0577d19 (−0.034) roughly halved on this re-draw.
- **Time:** the three 900 s timeouts are real (ag-2455 twice, ag-2460 once). The ag-2455 draft that did answer took 292 s. Without the timeouts the gap is +6.8 s [−17, +30].
- **Cost:** the brief adds 1,425 input tokens per draft (I get +10.9% of the nobrief input; the verdict says 9.2%) and +$0.015 per pair. Each arm had 7 repairs.
- **The nobrief request was not clean** (confirmed):
  - 148 of 1,542 hint lines cite S-ids that no longer exist;
  - two "brief" mentions per request;
  - the context note is in all 30 requests.
  - The verdict misses one thing: those dangling hint lines still name structure types ("cross-coupled pair S7", "tail S3 and its pair"). So the nobrief arm still received part of the structure recognition. The proposed clean-up ("tail XM5 of diff pair XM1/XM2") would give more of it, making the new arm a different treatment.
- **Held-out conditional precision table** (cond_precision_dev90): I re-ran a copy and got the same lines, only ordered differently. Tail-centred at 0 of 5 on the other 60 pairs holds (95% upper bound 0.43).
- **ag-972 level pull holds:** all 6 arms with a brief (v1 or v2) put the same-level pairs in one row, and none of the 3 arms without one do. DF-X there is 0.405–0.502 with a brief against 0.568 / 0.790 / 0.587 without.

### Draft-to-draft noise
- **No request was ever answered twice.** No draft or LLM-direct fingerprint in any dev ledger was answered live more than once. The b0577d19 draft_only arm replayed the pilot drafts from cache, so it is not an independent re-draw either.
- **Proxy:** I used arm pairs that differ in something with no measured effect.
  - The per-pair DF-X difference has SD 0.066 for brief2 − nobrief, 0.081 for old −noprior, and about 0.10 across commits.
  - That puts one draft's SD at roughly 0.05.
  - The smallest effect detectable with 80% power is 0.034 on 30 pairs, 0.020 on 90 and 0.014 on 180.
- **The nobrief draw has outliers in both directions.** Of nine arms (the three at 594528a4, six at b0577d19 / LLM-direct):
  - ag-1211: nobrief 0.645 is the highest; the others are 0.47–0.54.
  - ag-2533: nobrief 0.768 is the highest.
  - ar-6206: nobrief 0.569 is the lowest; brief2's +0.199 win there comes from a pair with 0 claims.
  - ct-013: nobrief 0.645 is low; LLM-direct, with no brief at all, scores 0.791.
- **Claim-level disagreement is at noise level** (rv_noise_claims.txt):
  - brief2 vs nobrief disagree on 58 of 514 claims (11.3%).
  - That is lower than drafts that had the same brief (14.4% old_v1 vs old_noprior, 16.3% vs old_noex) or no brief on either side (14.0–15.4%).
  - The net +2 has a CI over pairs of [−17, +23].
  - brief2 does follow 22 more claims than nobrief (CI [0, +48]; per pair 10 vs 6, p 0.45), but mostly in ag-2455 (10 vs 1) and ag-2456 (6 vs 1). The official drawing follows only 24 of those 40 extra claims (60%, against 70% overall).

### Claims that fail or are not established
1. **The whole (c) list** (24 helped / 16 hurt / 12 lost / 6 avoided read as statement effects) is indistinguishable from re-draw noise.
2. **"Rates are read as instructions" fails.**
   - On the 38 statements rated below 50%, brief2 follows 12. Arms without any brief follow more: old_nobrief 15, LLM-direct 17. briefv1, which states no rates, follows 11.
   - nobrief's 8 is the outlier. The disagreements split 6 vs 2 (p about 0.29).
   - The ag-1211 −0.124 is spread over tau_y −0.31, port_side −0.33 and row_ari −0.17, and comes from nobrief's high draw, not from the tail being centred.
3. **"[bias; drives gates only] pulls ports inside" fails.**
   - Of 69 gate-only ports the official drawing puts on a side, brief2 draws 13 inside, briefv1 15, nobrief 3.
   - But old_nobrief draws 13 and LLM-direct 14, both without a brief, while old_norules draws 1 and old_noprior 8, both with one.
4. **port_side 0.774 vs 0.810:** nobrief's 0.810 is the highest of the nine arms; the others are 0.696–0.774. Its contribution to the DF-X difference is −0.005 [−0.012, +0.002].
5. **The remaining level-row pull fails overall** (rv_mech.json).
   - brief2 0.566 sits inside the range of the no-brief arms (0.509, 0.560, 0.557); brief2 − nobrief = +0.057 [−0.041, +0.159].
   - The Spearman −0.46 against row_ari is built into the metric: both are measured on the same drawings, so it says nothing about the brief as a cause.
   - It holds for v1 (briefv1 0.613, old_v1 0.695) and for ag-972 only.
6. **Medium diff pairs "over-applied":** brief2 actually agrees with the official drawing more often (15 of 22 vs 13 of 22).
   - **Rail-like:** v2 follows it 3 of 7 times against 7 of 7 for the old v1 arms, so v2 fixed it; the 0.57 vs 0.71 is one instance.
   - **Mirror one-row:** 26–30 across all arms.
7. **ct-013:** the brief does call Vcont an output, but the +0.087 is nobrief's low draw.
8. **"The brief's real help is mirror images"** is not supported overall: brief2 and nobrief both agree with the official drawing on 41 of 59 mirror-image claims. ag-2455 ranges 0.355–0.548 with a brief and 0.363–0.488 without.
9. **label_f1 +0.062** (worth +0.006 DF-X, CI [−0.002, +0.015]) is noise, as the verdict says. label_f1 v1 ranges 0.56–0.62 across arms.
10. **The two "gate-passing" check codes** (converter inductor, stage bridge) rest on 3 and 1 held-out cases. The 95% lower bounds are 0.44 and 0.21, so they do not show precision ≥ 0.75.
11. **The live check is miscalibrated.**
    - Of the three no-brief draws available (all in other contexts), port_side ≥ 0.79 fails 2 of 3 (0.763, 0.696), "gate-only ports inside ≤ 5" fails 2 of 3 (13, 14), and same-level ≤ 0.53 fails 2 of 3 (0.560, 0.557).
    - The DF-X test is cross-version. The house rules, hint rationales and context note all change too, not "only the request text" of the brief. Cross-commit SD is about 0.10, so it fails by chance about 15% of the time.
    - The verdict gives no branch for what happens on a fail.
12. **Tiers:** 317 of 514 claims, and 49 of the 58 disagreements, come from complex pairs. DF-X by tier is complex −0.011, medium +0.010, simple +0.009; no tier shows an effect.

### Protocol
- **Ablation list:** −nobrief is a pre-registered ablation. Dropping the brief is allowed only as an amendment recorded in EXPERIMENT_PROTOCOL before #51, and the paper must report it as explored and dropped (dev only).
  - The constants-table row "brief v2 statement pruning (R5)" then no longer applies.
- **One commit per table:** a cross-version probe check breaks this in spirit.
- **Decisions before dev_confirm90:** A meets this, and it avoids re-running #51 if dev_confirm90 then showed "unchanged".

### Decision I would take
**Option A, amended:**
1. Remove the brief text from the draft request before #51. Keep −brief2 and −briefv1 as exploration knobs.
   - Do the reference clean-up: device names instead of S-ids, H3.1 and house_rules line 3, the context note.
   - Justify it only on the component rule: +0.003 [−0.020, +0.026], n.s., +$0.015 per pair, and the brief duplicates the house rules and other sections. Do not record the (c) mechanisms as findings, except v1's level line and ag-972.
2. Add no new check codes now.
3. Replace the 30-draft probe check with a same-commit test.
   - **Preferred:** pre-register `draft_only-brief2` as an exploration arm in #51 on dev_confirm90, paired with the new default: about 90 drafts, detects about 0.020. State the rule in advance: reconsider the brief before val only if brief2 beats the new default with ≥ 6 differing pairs and Wilcoxon p < 0.05.
   - **Alternative:** if a check is wanted before #51, run both arms at the new commit on probe30 (60 drafts) with only a DF-X non-inferiority margin. Report the mechanism metrics without making them pass criteria.
4. Include draft_only-noprior in #51 (I agree with the verdict). The cleaned hints become the only prompt-side carrier of structure, and their text changes.

### Files
All in /tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/brief_verdict/review/:
- rv_claims.py, rv_claims_sample.json, rv_claims_all.json (claim classification)
- rv_noise_claims.py, rv_noise_claims.txt, rv_noise_claims.json (claim-level noise)
- rv_dfx.py, rv_dfx.txt, rv_dfx.json (paired DF-X and noise)
- rv_mech.py, rv_mech.json (level rows, ports inside)
- rv_ports.py, rv_ports.json (gate-only ports on the 69-port basis)
- rv_cond_precision_copy.py, cond_precision_dev90.txt, cond_precision_dev90.json (the re-run)