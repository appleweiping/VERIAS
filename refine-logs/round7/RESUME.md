# Where the project stands (updated 2026-11-22, round 8)

The target is `refine-logs/round8/TARGET.md`: a paper at least as strong as AMSchem (arXiv:2611.12333), with the
framework at state of the art. The bar, the gap analysis, the revised goal (in Chinese) and the decisions the user
must make are all there.

## Done in round 8 (dev branch, all pushed)
- **Readability engine work.**
  - Merged (03d8ddd5). On dev_confirm90: bends −23%, crossings −49%, area −40%, DF-X +0.016, 90/90 exact.
  - xschem gate: 89/90 per arm. The one failure was a source-value bug, now fixed (edafa7b8).
  - The switched-capacitor type check holds over all 36 dev pairs of the type: −0.004 n.s.
- **AMSchem Core40 (benchmark B1).**
  - Downloaded (local only, no license) and imported: 40/40 correspondence, tiers 13 / 20 / 7.
  - Locked like test (`n2s.benches.LOCKED`).
  - Their reported results: `results/r8/amschem_reported.md`.
- **AMSchem's metrics** (`n2s.amschem_metrics`): Valid, R_overlap, S_cross, S_bend, S_rel, S_orient.
  - In every run record and in analyze7's tables.
  - Backfill for saved records: `scripts/r8/add_amschem.py`.
- **AMSchem re-implemented** (`n2s.baselines.amschem7`, `scripts/r8/run_amschem.py`):
  - three stages, Direct-IR and Direct-IR + Few-shot;
  - offline tests pass;
  - a 2-pair live smoke test is in `runs/r8_smoke`.
- **Model access layer documented** for other users' APIs: `docs/MODEL_ACCESS.md`.
- **Component decisions, by the component rule** (EXPERIMENT_PROTOCOL "Components of the method"):

  | Component | Decision | Evidence |
  |---|---|---|
  | Analysis brief | out | +0.003 n.s.; its statements are followed without it |
  | Candidate C (exemplar copy) | out (opt-in `-copy`) | +0.000 |
  | W_ARRANGEMENT | 0 | n.s. out of calibration |
  | R4 (internal nets wired) | out (opt-in) | fails readability non-inferiority |
  | B′ (mirror post-pass) | in | +0.0068, p 0.006, non-inferior |
  | Arrangement checks | pending | the live `-nocheck` ablation |
  | Realisation (candidate B) | in, as a trade-off | DF-X +0.011 almost all from port sides, +6 bends |

  A port-only repair (A-ports) was explored as a fix for realisation's bends and failed (negative result in
  DEV_LOG).
- **Pre-registered before any val or test read:**
  - the val60 subset (`data/r7_bench/VAL_SUBSETS.json`);
  - Holm-adjusted p within families.
- **Paper draft:** related work and setup in `paper/r7/`.

## Next, in order (the live steps spend model budget: the user said it is tight)
1. **AMSchem live smoke on 2 dev pairs.** Check that it is sane, then run it on dev_probe30.
2. **dev_confirm90, all arms at one commit:**
   - the method, `llm_draft_loop`;
   - ablations: `-noprior`, `-norules`, `-noex`, `-nosel`, `-nomirror`, `-nocheck`, `-norealise`, no draft
     (`llm_loop+ex3`);
   - the `draft_only-brief2` exploration arm;
   - matched controls;
   - LLM-direct;
   - AMSchem (3 arms);
   - EEschematic on probe30.
3. Val60 go/no-go, then the freeze and tag.
4. **Test runs:** B2 (test_llm 573 / test_ablation 150) and B1 (Core40, all arms), then B3 (ALIGN).
5. Human study, backbone study (both need the user's decisions), PPT (`make_deck.py --root`), paper, README.

## Open decisions for the user (TARGET.md section 6)
- API budget for 2 more backbones.
- Human raters (at least 10).
- Weave CLI permission.
- The compute plan: about 15k–18k model calls on the subscription.
