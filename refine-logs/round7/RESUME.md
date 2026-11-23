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

## Test results at r8-freeze (DEV_LOG 2026-11-22/23; results/r8/test_*.md, core40*.md)
| comparison | result |
|---|---|
| method, test_llm 573 | DF-X 0.734, 573/573 deliverable, 1.17 calls |
| vs LLM-direct (pre-registered) | +0.030 [+0.020, +0.040], p < 1e-4, same calls |
| vs AMSchem 3-stage, test_ablation150 | +0.055 [+0.031, +0.077], Holm p < 1e-4 (AMSchem 7.1 calls) |
| vs AMSchem, Core40 | +0.068 [+0.022, +0.122], Holm p 0.006; Valid 100/100/100 vs 92/100/86 |
| K2 realisation | +0.009, Holm p 0.002; guard: no fidelity cost, −0.29 crossings, −3.4 bends |
| K1 | house rules +0.041, exemplars +0.016 (both significant); prior hints and checks neutral |

## Running lanes (setsid; logs next to the scripts)
- `runs/r8_freeze/laneT3.sh` (n2s_frz): EEschematic on test_eesch (30), the last test stage.
- `runs/r8_b3_40eb51eb/laneB3m.sh` (n2s_b3 at c4d5a81c, root runs/r8_b3_c4d5a81c): B3's model arms, chained after
  lane T3.
- Done: every other test stage; B3 runs 1 (40eb51eb) and 2 (c4d5a81c) of the deterministic arms.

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
