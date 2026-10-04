cd /media/lenovo/data2/netlist2schematic/dev
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
export PYTHONHASHSEED=0
if [ "${RESCORE_EESCH:-0}" = 1 ]; then
  $PY scripts/rescore.py --run ../runs/F_eesch --set ag_abl_sm --workers 8 2>&1 | tail -1
fi
cd ../runs
$PY ../dev/scripts/analyze_v2.py --runs . --out ../results_v2 > ../logs/analyze_v2.log 2>&1
echo "rc=$?"
tail -5 ../logs/analyze_v2.log
