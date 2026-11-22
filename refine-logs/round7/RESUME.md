# Where the project stands (updated 2026-11-22, round 8, afternoon)

The target is `refine-logs/round8/TARGET.md`: a paper at least as strong as AMSchem (arXiv:2611.12333), with the
framework at state of the art. The bar, the gap analysis, the revised goal (in Chinese) and the decisions the user
must make are all there.

## The method's components and their status (dev_confirm90; DEV_LOG 2026-11-22 entries)
| | component | status | evidence |
|---|---|---|---|
| K1 | draft + repair: Claude writes the xschem file; the gate's blame and the picture of the saved file go back to it | in | ablations -norules / -noex / -noprior / -nocheck running as no-loop arms (lane L) |
| K2 | realisation B / B': the engine redraws the draft's intent, exact by construction, ports at the edge, mirror post-pass | in | +0.021 DF-X over A; reads worse: crossings +0.6, bends +5 |
| K2 fix | the draft's label nets stay labels (label_pitch "keep" for pinned draft plans) | measuring | no-call replay, runs/r8_lpkeep_dev; interim (16 pairs) DF-X +0.0055, crossings −0.31, bends −2.5 |
| K3 | look -> fix | old loop: neutral on DF-X, harmful on readability | the verified loop K3' (814f47b6) mostly abstains or is rejected; lane K finishing |
| K4 | selection | learned score: harmful vs the guard | K4' guard: B' unless more crossings than A or > 1.5 A + 2 bends; offline 0.691 at crossings 0.39 / bends 12.7 |

Expected next decision: remove K3 (its look -> fix -> verify role lives in K1's repair, which shows the real picture
and verifies). The method becomes draft + repair -> B' (with the K2 fix) -> guard: about 1.3 calls per pair.
Record the decision in EXPERIMENT_PROTOCOL before val.

## Running lanes (setsid; logs next to the scripts)
- `runs/r8_probe_83eefe70/laneH.sh`: LLM-direct on rest60 (n2s_run, 83eefe70).
- `runs/r8_probe_83eefe70/laneJ.sh`: AMSchem x3 on rest60 (n2s_am, 1ae03573).
- `runs/r8_k34_814f47b6/laneK.sh`: verified loop, -openloop, the verified random control, -learnsel replay (n2s_k34).
- `runs/r8_k34_814f47b6/laneL.sh`: K1 ablations as no-loop arms. Replaced lane I, whose look calls used the
  old loop's prompts.
- `runs/r8_lpkeep_dev/lane.sh` and `lane2.sh`: label_pitch first vs keep (no calls; n2s_k34 vs n2s_lp).

## After the lanes
1. Adopt the K2 fix if non-inferior. Decide K3 / K4 and record the decisions.
2. One commit C2. Every dev arm replays from the cache at C2 for free (method, ablations, LLM-direct, AMSchem),
   plus the deterministic arms. Then the dev table by tier, type and dataset.
3. Val60 go/no-go, then freeze and tag.
4. **Test.** B2 test_llm 573 / test_ablation 150; B1 Core40 (AMSchem's own benchmark); B3 ALIGN.
5. The backbone study at scale (Sonnet / Haiku; results/r8/backbone_pilot.md). The human study, which needs raters
   (the user's decision). PPT, paper, README.

## Baseline status
- **AMSchem (fixed, 1ae03573).** probe30: valid 30/30, DF-X 0.630 (ours 0.693). Rest60 running.
- **EEschematic** (594528a4). probe30: 25 pairs, deliverable 2/25, about 71 calls and 182k output tokens per pair.
- **Weave, ELK, rules, prior, oracle:** 90/90 at 83eefe70.
