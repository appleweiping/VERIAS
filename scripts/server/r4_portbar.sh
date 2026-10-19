#!/usr/bin/env bash
# Round 4, 2026-10-19: re-run of the designer-search experiments with port terminals kept off gate bars
# (representation.port_bar; mentor request: the gate bar of a mirrored pair is drawn as one straight horizontal wire).
# Same inputs, intents (frozen files, no new LLM calls), budget, seeds and worker cap as r4_final; only the realizer
# switch differs. R3b pools (runs/r4_pools) are the earlier system and are not re-run.
#   bash scripts/server/r4_portbar.sh > /root/autodl-tmp/n2s/logs/r4_portbar.log 2>&1
# Phases: (0) reproduction of two frozen jobs with 'noportbar' (same sha256 = same environment); (A) rule intent, LLM
# intent, primary arm; (B) the other designer arms and the experience arm (frozen experience intents); (C) H4 names
# removed; (D) rule-intent attribution; (E) intent-sampling variance (frozen T=1 intents); (F) E3 engine ablations
# (the six active flags); (G) analysis; (H) independent native LVS of every selected designer drawing.
set -uo pipefail
N=/root/autodl-tmp/n2s
source $N/env_seeta.sh
cd $N/repo
export PYTHONPATH=$PWD/src:$PWD:$PWD/scripts
OUT=$N/runs/r4_portbar
W=${WORKERS:-6}
S=0,100,200
L=$PWD/results/round4_llm
K=$L/intents_k; NK=$L/intents_nok; A=$L/intents_k_anon
X=$N/runs/r4_final/intents_kexp; V=$N/runs/r4_var
IDS9=telescopic_ota,high_speed_comparator,double_tail_sense_amplifier,switched_capacitor_filter,telescopic_ota_with_bias,current_mirror_ota,cascode_current_mirror_ota,five_transistor_ota,sc_dc_dc_converter
mkdir -p $OUT
git rev-parse HEAD > $OUT/COMMIT
git status --porcelain > $OUT/DIRTY

# (0) the frozen behaviour must reproduce byte for byte on this server
python scripts/r4_run_designer.py --out $OUT/repro --workers 2 --seeds 0 \
  --ids telescopic_ota_with_bias,current_mirror_ota --arms "rules+noportbar"
python scripts/r4_compare_repro.py --new $OUT/repro --frozen $N/runs/r4_final/designer --arm rules
echo PHASE0_DONE

# (A) the three main arms
python scripts/r4_run_designer.py --out $OUT/designer --workers $W --seeds $S --arms "rules,$K,$K+skills"
python scripts/r4_analyze_pools.py --run $OUT/designer --split all
echo PHASEA_DONE

# (B) the remaining designer arms
python scripts/r4_run_designer.py --out $OUT/designer --workers $W --seeds $S --arms \
"$NK+skills,$K+skills+coax,$K+skills+noprop,$K+skills+nolabels,$K+skills+noctrl,$K+skills+jsel,$X+skills"
python scripts/r4_analyze_pools.py --run $OUT/designer --split all
echo PHASEB_DONE

# (C) H4: names removed (rails kept)
python scripts/r4_run_designer.py --out $OUT/anon --workers $W --seeds $S --inputs $L/anon_inputs \
  --arms "rules,$A+skills"
python scripts/r4_analyze_pools.py --run $OUT/anon --split all --rename $L/anon_inputs
echo PHASEC_DONE

# (D) rule-intent attribution; (E) intent-sampling variance
python scripts/r4_run_designer.py --out $OUT/rulesabl --workers $W --seeds $S --ids $IDS9 --arms "rules+jsel,rules+noprop"
python scripts/r4_analyze_pools.py --run $OUT/rulesabl --split all
python scripts/r4_run_designer.py --out $OUT/var --workers $W --seeds $S \
  --arms "$V/intents_k_t1s1+skills,$V/intents_k_t1s2+skills"
python scripts/r4_analyze_pools.py --run $OUT/var --split all
echo PHASEDE_DONE

# (F) E3 engine ablations of the primary arm (the flags that are active in the designer search)
E=""; for f in gate_side=none nosym noorder norailrow rrr0 nodecorate; do E="$E,$K+skills+e:$f"; done; E=${E#,}
python scripts/r4_run_designer.py --out $OUT/e3 --workers $W --seeds 0,100 --ids $IDS9 --arms "$E"
python scripts/r4_analyze_pools.py --run $OUT/e3 --split all
echo PHASEF_DONE

# (G) analysis with the r4_portbar configs (R3b from runs/r4_pools as before)
O=$N/results_r4_portbar
mkdir -p $O
python scripts/r4_summarize.py --config scripts/server/r4_portbar_summary_config.json --out $O/summary > $O/summary.log 2>&1
for c in e3 var rulesabl; do
  python scripts/r4_summarize.py --config scripts/server/r4_portbar_${c}_config.json --out $O/${c}_summary > $O/$c.log 2>&1
done
python scripts/r4_robustness.py --config scripts/server/r4_portbar_summary_config.json --out $O/robustness \
  --versus "Rule intent,R3b control (J),LLM intent" > $O/robustness.log 2>&1
python scripts/r4_check_gate_bars.py $OUT/designer --glob "cand_*.drawio" --json $O/gate_bars_all_candidates.json \
  > $O/gate_bars.log 2>&1
echo PHASEG_DONE

# (H) independent native LVS of every selected designer drawing
python scripts/r4_lvs_selected.py --run $OUT/designer --out $OUT/lvs_designer --workers $W
echo PORTBAR_DONE
