set -e
cd /media/lenovo/data2/netlist2schematic/dev
OUT=/media/lenovo/data2/netlist2schematic/examples_all_v2
mkdir -p "$OUT"
/media/lenovo/data2/anaconda3/envs/n2s/bin/python scripts/export_outputs_v2.py --out "$OUT/all_outputs_round2"
du -sh --apparent-size "$OUT"
find "$OUT" -type f | wc -l
find "$OUT" -type f -size +50M | head
tar cf /media/lenovo/data2/netlist2schematic/all_outputs_round2.tar -C "$OUT" all_outputs_round2
ls -la /media/lenovo/data2/netlist2schematic/all_outputs_round2.tar
