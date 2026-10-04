cd /media/lenovo/data2/netlist2schematic/dev
while ! grep -q STAGE1_DONE ../logs/stage1.log 2>/dev/null; do sleep 60; done
echo "stage1 done at $(date); launching stage 2 (FINAL=agent_labels)" >> ../logs/stage2.log
FINAL=agent_labels bash scripts/launch_v2_stage2.sh >> ../logs/stage2.log 2>&1
