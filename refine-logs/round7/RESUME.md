# Where the project stands (updated 2026-11-22, round 8, evening)

The target is `refine-logs/round8/TARGET.md`: a paper at least as strong as AMSchem (arXiv:2611.12333), with the
framework at state of the art. The bar, the gap analysis, the revised goal (in Chinese) and the decisions the user
must make are all there.

## The method (frozen at `r8-freeze`; code = C2, 1b8a23e4, plus a harness flag)
The arm is `llm_draft`: K1 draft + repair -> K2 candidate B' (with the K2 label fix) -> K4' guard. About 1.3-1.4
model calls per pair. K3 (look -> fix) is out. EXPERIMENT_PROTOCOL "Components after the live dev_confirm90 run" and
"Val60 go/no-go at C2 and the freeze" record the decisions.

| | dev90 (results/r8/dev90_c2*.md) | val60 (results/r8/val60_c2*.md) |
|---|---|---|
| method DF-X | 0.694 | 0.652 |
| no K2 (`draft_only`) | −0.018, Holm p 0.002 | −0.003, n.s. |
| no guard (`-nosel`) | +0.007 n.s.; crossings +0.42, bends +4.5 | +0.007 n.s.; crossings +0.45, bends +7.7 |
| learned selection (`-learnsel`) | −0.001; crossings +0.11, bends +2.7 | +0.002; crossings +0.13, bends +3.3 |
| LLM-direct | −0.022 (p 0.18) | −0.030 (p 0.020) |
| AMSchem 3-stage | −0.068 (Holm p 0.0003) | not run on val |

## Running lanes (setsid; logs next to the scripts)
- `runs/r8_c2_1b8a23e4_val/laneV.sh`: LLM-direct on val60, then the deterministic arms on val60 (n2s_c2).
- `runs/r8_probe_83eefe70/laneJ.sh`: AMSchem 3-stage on rest60 (n2s_am, 1ae03573). When done, replay AMSchem x3 at
  C2 for all 90 dev pairs (cache read) for the dev table.
- `runs/r8_k34_814f47b6/laneL.sh`: K1 ablations `-norules` / `-noex` / `-noprior` / `-nocheck` on dev90 (n2s_k34).
  When done, replay them at C2 (cache read).
- `runs/r8_freeze/laneT1.sh`: the deterministic arms on test_llm, Core40, then the whole test split (n2s_frz at
  r8-freeze).
- `runs/r8_freeze/laneT2.sh`: the method on test_llm (live) + replays, LLM-direct, then Core40 (method, LLM-direct,
  AMSchem x3). Start it when lane J ends, so at most three live lanes run at once.
- `runs/_archive_r6/pack.sh`: packs the superseded round-6 runs (disk).

## After those (the protocol's run order)
5. test_ablation150: AMSchem x3, then the K1 ablations (live).
6. EEschematic on test_eesch (30; longest-prefix rule).
7. B3 ALIGN: register its harness and sample first.
8. E5 backbones (Sonnet / Haiku; results/r8/backbone_pilot.md), E7 robustness and variance, E9 downstream readback,
   E10 failures. The human study needs raters (the user's decision).
9. Tables, paper (results / intro / abstract), PPT, README, push.

## Baseline status
- **AMSchem (fixed, 1ae03573; replayed at C2).** dev90: 3-stage 0.625 (ours 0.694, +0.068, Holm p 0.0003), Direct-IR 0.490, few-shot 0.572 (results/r8/dev90_c2_full.md).
- **EEschematic** (594528a4). probe30: 25 pairs, deliverable 2/25, about 71 calls and 182k output tokens per pair.
- **Weave, ELK, VB planner, AC shelf, rules, prior, oracle:** 90/90 at C2 on dev.
