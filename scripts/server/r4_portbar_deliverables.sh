#!/usr/bin/env bash
# Round 4, 2026-10-19: deliverables and figure panels from the port_bar re-run (runs/r4_portbar/designer).
#   bash scripts/server/r4_portbar_deliverables.sh > /root/autodl-tmp/n2s/logs/r4_portbar_deliv.log 2>&1
# (1) the rule-intent selected drawings at seed 0 as named, re-verified, independently checked deliverables;
# (2) the qualitative-figure panels of the double-tail sense amplifier (rule intent and LLM intent + skills, seed 0;
#     the designer drawing and the R3b panel are unchanged).
set -uo pipefail
N=/root/autodl-tmp/n2s
source $N/env_seeta.sh
cd $N/repo
export PYTHONPATH=$PWD/src:$PWD:$PWD/scripts
D=$N/runs/r4_portbar/designer
O=$N/results_r4_portbar
mkdir -p $O/figs
python scripts/r4_export_deliverables.py --run $D --arm-suffix rules --seed 0 --out $O/deliverables_rules_s0
sel() {  # selected drawing of (arm, circuit, seed 0)
  python - "$D" "$1" "$2" <<'EOF'
import json, sys
from pathlib import Path
run, arm, cid = sys.argv[1:4]
for d in sorted(Path(run).iterdir()):
    f = d / "row.json"
    if f.exists():
        r = json.loads(f.read_text())
        if r["arm"].split("/")[-1] == arm and r["cid"] == "al_" + cid and int(r["seed"]) == 0:
            print(d / f"cand_{r['selected_idx']:03d}.drawio")
EOF
}
python scripts/r4_figures.py --out $O/figs dtsa_rules=$(sel rules double_tail_sense_amplifier) \
  dtsa_llm=$(sel intents_k+skills double_tail_sense_amplifier)
echo DELIV_DONE
