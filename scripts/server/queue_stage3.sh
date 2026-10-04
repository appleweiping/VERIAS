cd /media/lenovo/data2/netlist2schematic/dev
while ! grep -q STAGE2_DONE ../logs/stage2.log 2>/dev/null; do sleep 120; done
echo "stage2 done at $(date); launching stage 3" >> ../logs/stage3.log
FINAL=agent_labels bash scripts/launch_v2_stage3.sh >> ../logs/stage3.log 2>&1
